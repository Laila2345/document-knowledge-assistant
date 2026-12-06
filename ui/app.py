"""Streamlit interface: upload documents, chat with them through the API, give feedback."""

import os

import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000")
# Online demo (Streamlit Community Cloud): the API runs inside the Streamlit process instead of a separate server.
EMBEDDED_API = os.getenv("EMBEDDED_API") == "1"

st.set_page_config(page_title="Document Knowledge Assistant", page_icon="📚", layout="wide")
st.title("📚 Document Knowledge Assistant")
st.caption("Posez vos questions sur votre documentation : chaque réponse cite les passages utilisés.")


@st.cache_resource(show_spinner="Chargement du modèle et de la démo ERP…")
def embedded_client():
    from fastapi.testclient import TestClient

    from api.main import app as api_app

    client = TestClient(api_app)
    client.post("/demo/erp")  # the online demo starts with the ERP guide already indexed
    return client


def api(method: str, path: str, **kwargs):
    if EMBEDDED_API:
        response = embedded_client().request(method, path, **kwargs)
        if response.status_code >= 400:
            st.error(response.json().get("detail", "Erreur inattendue"))
            return None
        return response.json()
    try:
        response = requests.request(method, f"{API_URL}{path}", timeout=120, **kwargs)
    except requests.ConnectionError:
        st.error(f"L'API n'est pas joignable sur {API_URL}. Lancez-la avec `uvicorn api.main:app`.")
        st.stop()
    except requests.Timeout:
        st.warning("L'API est en train de démarrer : au premier lancement, elle télécharge le modèle d'IA "
                   "(quelques minutes). Rechargez la page dans un instant.")
        st.stop()
    if response.status_code >= 400:
        st.error(response.json().get("detail", "Erreur inattendue"))
        return None
    return response.json()


if "history" not in st.session_state:
    st.session_state.history = []
if "rated" not in st.session_state:
    st.session_state.rated = set()

with st.sidebar:
    st.header("Documents")
    if st.button("🏭 Charger la démo ERP", help="Indexe un guide utilisateur d'ERP fictif (NovaERP)"):
        result = api("POST", "/demo/erp")
        if result:
            st.success(f"Guide ERP indexé : {result['chunks']} passages")

    uploaded = st.file_uploader("Ajouter des fichiers PDF, TXT ou MD", type=["pdf", "txt", "md"],
                                accept_multiple_files=True)
    if uploaded and st.button("Indexer les documents", type="primary"):
        for file in uploaded:
            with st.spinner(f"Indexation de {file.name}…"):
                result = api("POST", "/documents", files={"file": (file.name, file.getvalue())})
            if result:
                st.success(f"{file.name} : {result['chunks']} passages indexés")

    docs = api("GET", "/documents") or {"documents": []}
    for doc in docs["documents"]:
        col1, col2 = st.columns([4, 1])
        col1.write(f"**{doc['name']}** · {doc['chunks']} passages")
        if col2.button("🗑", key=f"del-{doc['name']}", help="Retirer de l'index"):
            api("DELETE", f"/documents/{doc['name']}")
            st.rerun()
    if not docs["documents"]:
        st.info("Aucun document indexé.")

    st.header("Questions fréquentes")
    faq = api("GET", "/faq") or {"questions": []}
    for i, faq_question in enumerate(faq["questions"]):
        if st.button(faq_question, key=f"faq-{i}"):
            st.session_state.pending_question = faq_question

    st.header("Avis des utilisateurs")
    stats = api("GET", "/feedback/stats") or {}
    if stats.get("total"):
        st.metric("Réponses utiles", f"{stats['satisfaction']:.0%}", help=f"{stats['total']} avis")
        if stats["to_review"]:
            with st.expander("Questions à revoir"):
                for item in stats["to_review"]:
                    st.write(f"• {item['question']}" + (f" — {item['comment']}" if item["comment"] else ""))
    else:
        st.caption("Pas encore d'avis.")

    health = api("GET", "/health") or {}
    st.caption(f"Mode de réponse : {'LLM (Groq)' if health.get('llm') == 'groq' else 'extractif (sans clé LLM)'}")


def send_feedback(index: int, helpful: bool) -> None:
    turn = st.session_state.history[index]
    question = st.session_state.history[index - 1]["content"]
    api("POST", "/feedback", json={
        "question": question, "answer": turn["content"], "helpful": helpful,
        "comment": st.session_state.get(f"comment-{index}", ""),
        "sources": [f"{s['document']} p.{s['page']}" for s in turn.get("sources", [])],
    })
    st.session_state.rated.add(index)


for index, turn in enumerate(st.session_state.history):
    with st.chat_message(turn["role"]):
        st.markdown(turn["content"])
        for source in turn.get("sources", []):
            with st.expander(f"[{source['number']}] {source['document']}, page {source['page']} "
                             f"(similarité {source['score']:.2f})"):
                st.write(source["excerpt"])
        if turn["role"] == "assistant":
            if index in st.session_state.rated:
                st.caption("Merci pour votre avis.")
            else:
                col1, col2, col3 = st.columns([1, 1, 6])
                col3.text_input("Commentaire (optionnel)", key=f"comment-{index}", label_visibility="collapsed",
                                placeholder="Commentaire (optionnel)")
                col1.button("👍", key=f"up-{index}", on_click=send_feedback, args=(index, True))
                col2.button("👎", key=f"down-{index}", on_click=send_feedback, args=(index, False))

question = st.chat_input("Posez une question sur vos documents") or st.session_state.pop("pending_question", None)
if question:
    st.session_state.history.append({"role": "user", "content": question})
    with st.spinner("Recherche dans les documents…"):
        result = api("POST", "/ask", json={"question": question})
    if result:
        st.session_state.history.append(
            {"role": "assistant", "content": result["answer"], "sources": result["sources"]}
        )
    st.rerun()
