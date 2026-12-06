# Document Knowledge Assistant

[![CI](https://github.com/Laila2345/document-knowledge-assistant/actions/workflows/ci.yml/badge.svg)](https://github.com/Laila2345/document-knowledge-assistant/actions/workflows/ci.yml)

Assistant conversationnel qui répond en langage naturel à des questions sur une documentation (PDF, TXT, Markdown), en **citant les passages utilisés** comme sources.

Projet réalisé par **Laila Anflousse**, étudiante en Master 2 Ingénierie Logicielle (Faculté des Sciences d'Agadir).

## Fonctionnalités

- **Import de documents** PDF, TXT et Markdown, avec extraction du texte page par page.
- **Recherche sémantique** : les passages sont découpés, transformés en vecteurs (embeddings) et indexés avec FAISS.
- **Réponses générées par un LLM** (Groq, Llama 3.3) à partir des seuls passages retrouvés, avec citations `[1]`, `[2]`.
- **Mode sans LLM** : sans clé API, l'assistant renvoie le passage le plus pertinent, toujours avec sa source.
- **Seuil de pertinence** : si aucun passage n'est assez proche de la question, l'assistant le dit au lieu d'inventer une réponse.
- **API REST** (FastAPI) et **interface web** (Streamlit) avec historique de conversation et sources dépliables.
- Index **persistant** sur disque, suppression et remplacement de documents.

## Architecture

```
            Import                                   Question
              │                                         │
              ▼                                         ▼
   ┌─────────────────────┐                  ┌─────────────────────┐
   │ Extraction (pypdf)  │                  │ Embedding question  │
   └──────────┬──────────┘                  └──────────┬──────────┘
              ▼                                        ▼
   ┌─────────────────────┐   vecteurs      ┌─────────────────────┐
   │ Découpage en        │ ──────────────▶ │ Index FAISS         │
   │ passages (LangChain)│   + métadonnées │ (similarité cosinus)│
   └──────────┬──────────┘                 └──────────┬──────────┘
              ▼                                        ▼  top-k passages ≥ seuil
   ┌─────────────────────┐                 ┌─────────────────────┐
   │ Embeddings          │                 │ LLM (Groq) : réponse│
   │ sentence-transformers│                 │ avec citations [n]  │
   └─────────────────────┘                 └─────────────────────┘
```

| Module | Rôle |
|---|---|
| `rag/loaders.py` | Extraction du texte (PDF page par page, TXT, MD) |
| `rag/chunking.py` | Découpage en passages avec chevauchement (`RecursiveCharacterTextSplitter`) |
| `rag/embeddings.py` | Embeddings multilingues (`paraphrase-multilingual-MiniLM-L12-v2`) |
| `rag/vector_store.py` | Index FAISS + métadonnées (document, page), sauvegarde sur disque |
| `rag/llm.py` | Appel au LLM Groq avec un prompt qui impose les citations |
| `rag/pipeline.py` | Orchestration : import, recherche, génération de la réponse |
| `api/main.py` | API FastAPI |
| `ui/app.py` | Interface Streamlit |

## Technologies

Python · FastAPI · Streamlit · FAISS · sentence-transformers · LangChain (text splitters) · pypdf · Groq (Llama 3.3) · pytest · Docker · GitHub Actions

## Lancer le projet

### Avec Docker

```bash
cp .env.example .env      # ajouter GROQ_API_KEY (optionnel)
docker compose up --build
```

- Interface : http://localhost:8501
- API et documentation interactive : http://localhost:8000/docs

### Sans Docker

```bash
python -m venv .venv && source .venv/bin/activate   # Windows : .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env

uvicorn api.main:app --reload                       # terminal 1
streamlit run ui/app.py                             # terminal 2
pytest                                              # tests
```

Au premier lancement, le modèle d'embeddings (environ 470 Mo) est téléchargé automatiquement.

Un document d'exemple est fourni : `data/sample/remote-work-policy.md`. Importez-le, puis demandez par exemple « Combien de jours de télétravail par semaine ? ».

## API

| Méthode | Route | Description |
|---|---|---|
| GET | `/health` | État de l'API et mode de réponse (`groq` ou `extractive-only`) |
| GET | `/documents` | Documents indexés et nombre de passages |
| POST | `/documents` | Importer un fichier (multipart, champ `file`) |
| DELETE | `/documents/{nom}` | Retirer un document de l'index |
| POST | `/ask` | `{"question": "..."}` → réponse, mode et sources |

Exemple de réponse :

```json
{
  "answer": "Les employés peuvent télétravailler jusqu'à deux jours par semaine [1].",
  "mode": "llm",
  "sources": [
    {"number": 1, "document": "remote-work-policy.md", "page": 1, "score": 0.71, "excerpt": "..."}
  ]
}
```

## Tests

`pytest` couvre l'extraction, le découpage, l'indexation, la recherche, la persistance, le remplacement et la suppression de documents, ainsi que les routes de l'API. Les tests utilisent un embedder déterministe, sans téléchargement de modèle. La CI GitHub Actions lance en plus l'API avec le vrai modèle, importe le document d'exemple et pose une question.

## Limites et pistes d'amélioration

- Les PDF scannés (images) ne sont pas lus : il faudrait ajouter une étape d'OCR.
- Index FAISS exact (`IndexFlatIP`) : adapté à quelques milliers de passages ; pour de gros volumes, utiliser un index approché (IVF, HNSW).
- Évaluer la qualité des réponses sur un jeu de questions annotées (précision de la recherche, fidélité aux sources).
- Ajouter un reranker (cross-encoder) pour améliorer l'ordre des passages.
