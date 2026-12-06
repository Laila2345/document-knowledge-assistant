"""Streamlit interface: upload documents and chat with them through the API."""

import os

import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(page_title="Document Knowledge Assistant", page_icon="📚", layout="wide")
st.title("📚 Document Knowledge Assistant")
st.caption("Ask questions about your documents. Every answer cites the passages it comes from.")


def api(method: str, path: str, **kwargs):
    try:
        response = requests.request(method, f"{API_URL}{path}", timeout=120, **kwargs)
    except requests.ConnectionError:
        st.error(f"The API is not reachable at {API_URL}. Start it with `uvicorn api.main:app`.")
        st.stop()
    if response.status_code >= 400:
        st.error(response.json().get("detail", "Unexpected error"))
        return None
    return response.json()


with st.sidebar:
    st.header("Documents")
    uploaded = st.file_uploader("Add PDF, TXT or MD files", type=["pdf", "txt", "md"], accept_multiple_files=True)
    if uploaded and st.button("Index documents", type="primary"):
        for file in uploaded:
            with st.spinner(f"Indexing {file.name}…"):
                result = api("POST", "/documents", files={"file": (file.name, file.getvalue())})
            if result:
                st.success(f"{file.name}: {result['chunks']} passages indexed")

    docs = api("GET", "/documents") or {"documents": []}
    for doc in docs["documents"]:
        col1, col2 = st.columns([4, 1])
        col1.write(f"**{doc['name']}** · {doc['chunks']} passages")
        if col2.button("🗑", key=f"del-{doc['name']}", help="Remove from the index"):
            api("DELETE", f"/documents/{doc['name']}")
            st.rerun()
    if not docs["documents"]:
        st.info("No document indexed yet.")

    health = api("GET", "/health") or {}
    st.caption(f"Answer mode: {'LLM (Groq)' if health.get('llm') == 'groq' else 'extractive (no LLM key)'}")

if "history" not in st.session_state:
    st.session_state.history = []

for turn in st.session_state.history:
    with st.chat_message(turn["role"]):
        st.markdown(turn["content"])
        for source in turn.get("sources", []):
            with st.expander(f"[{source['number']}] {source['document']}, page {source['page']} "
                             f"(similarity {source['score']:.2f})"):
                st.write(source["excerpt"])

question = st.chat_input("Ask a question about your documents")
if question:
    st.session_state.history.append({"role": "user", "content": question})
    with st.spinner("Searching the documents…"):
        result = api("POST", "/ask", json={"question": question})
    if result:
        st.session_state.history.append(
            {"role": "assistant", "content": result["answer"], "sources": result["sources"]}
        )
    st.rerun()
