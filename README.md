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
- **Démo « assistant ERP »** : un guide utilisateur d'ERP fictif (NovaERP) chargeable en un clic, avec des **questions fréquentes** prêtes à poser.
- **Avis des utilisateurs** 👍/👎 avec commentaire : taux de réponses utiles et liste des questions mal traitées, pour enrichir la documentation.
- **Évaluation de la qualité** de la recherche sur un jeu de questions annotées (hit rate, MRR), lancée à chaque push par la CI.

## Démo : assistant pour les utilisateurs d'un ERP

Cas d'usage visé : aider les utilisateurs d'un ERP à trouver rapidement une réponse fiable dans les guides utilisateurs (« comment créer une commande fournisseur ? », « que signifie ce message d'erreur ? »), au lieu de parcourir des dizaines de pages ou d'ouvrir un ticket.

- `data/erp-demo/guide-utilisateur-nova-erp.md` : guide **fictif** (connexion, achats, réception, stock, ventes, facturation, erreurs fréquentes). NovaERP n'existe pas ; avec une vraie documentation, il suffit d'importer les PDF des guides.
- `data/erp-demo/faq.json` : questions fréquentes affichées dans l'interface.
- `data/erp-demo/evaluation.json` : 14 questions annotées avec le passage attendu.

Dans l'interface : **Charger la démo ERP**, puis cliquer sur une question fréquente ou poser la sienne, et noter la réponse 👍/👎.

Évaluer la recherche avec le vrai modèle :

```bash
python scripts/evaluate.py            # tableau question par question + hit rate@4 et MRR
```

- **Hit rate@4** : part des questions pour lesquelles le bon passage figure parmi les 4 sources.
- **MRR** : 1 si le bon passage est en 1re position, 1/2 en 2e, etc., en moyenne.

**Résultat mesuré par la CI** (modèle `paraphrase-multilingual-MiniLM-L12-v2`, 14 questions) : **hit rate@4 = 100 %, MRR = 0,93** — le bon passage arrive en 1re position pour 12 questions sur 14, en 2e pour les 2 autres. Le découpage par section avec le titre de la section en tête de chaque passage a fait passer le bon passage en 1re position bien plus souvent qu'un découpage purement par taille.

La CI échoue si le hit rate passe sous 70 %, ce qui évite qu'une modification (taille des passages, modèle d'embeddings) dégrade la recherche sans qu'on s'en rende compte.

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
| `rag/chunking.py` | Découpage par section Markdown, titres de section en tête de passage, puis découpage avec chevauchement (`RecursiveCharacterTextSplitter`) |
| `rag/embeddings.py` | Embeddings multilingues (`paraphrase-multilingual-MiniLM-L12-v2`) |
| `rag/vector_store.py` | Index FAISS + métadonnées (document, page), sauvegarde sur disque |
| `rag/llm.py` | Appel au LLM Groq avec un prompt qui impose les citations |
| `rag/pipeline.py` | Orchestration : import, recherche, génération de la réponse |
| `rag/feedback.py` | Avis des utilisateurs (👍/👎), statistiques et questions à revoir |
| `rag/evaluation.py` | Évaluation de la recherche (hit rate, MRR) |
| `scripts/evaluate.py` | Évaluation sur le guide ERP de démo avec le vrai modèle |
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
- Sous Windows : double-cliquer sur `lancer-demo.bat` (Docker Desktop démarré) ; le navigateur s'ouvre quand la démo est prête. `arreter-demo.bat` l'arrête.

L'API et l'interface ont deux images séparées : l'interface (`Dockerfile.ui`) n'installe que Streamlit, sans PyTorch, ce qui allège le premier téléchargement.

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
| POST | `/demo/erp` | Indexer le guide ERP fictif de démo |
| GET | `/faq` | Questions fréquentes |
| POST | `/feedback` | `{"question", "answer", "helpful", "comment"}` → enregistre un avis |
| GET | `/feedback/stats` | Taux de réponses utiles et questions à revoir |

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

`pytest` couvre l'interface Streamlit (le vrai script est exécuté avec `streamlit.testing` : chargement de la démo, question fréquente, avis 👍), l'extraction, le découpage, l'indexation, la recherche, la persistance, le remplacement et la suppression de documents, ainsi que les routes de l'API. Les tests utilisent un embedder déterministe, sans téléchargement de modèle. La CI GitHub Actions lance en plus l'évaluation sur le guide ERP avec le vrai modèle, puis démarre l'API, importe les documents d'exemple, pose des questions et enregistre un avis.

## Limites et pistes d'amélioration

- Les PDF scannés (images) ne sont pas lus : il faudrait ajouter une étape d'OCR.
- Index FAISS exact (`IndexFlatIP`) : adapté à quelques milliers de passages ; pour de gros volumes, utiliser un index approché (IVF, HNSW).
- Évaluer aussi la fidélité des réponses générées par le LLM (pas seulement la recherche), par exemple avec RAGAS.
- Utiliser les avis 👎 pour repérer les manques de la documentation et constituer de nouvelles questions d'évaluation.
- Ajouter un reranker (cross-encoder) pour améliorer l'ordre des passages.
