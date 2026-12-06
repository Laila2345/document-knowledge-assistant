"""REST API: upload documents, list them, ask questions."""

import json
from functools import lru_cache
from pathlib import Path
from typing import List

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel, Field

from rag.config import get_settings
from rag.embeddings import SentenceTransformerEmbedder
from rag.feedback import FeedbackStore
from rag.loaders import UnsupportedFileError
from rag.pipeline import RagPipeline

MAX_UPLOAD_BYTES = 20 * 1024 * 1024
ERP_DEMO_DIR = Path(__file__).resolve().parents[1] / "data" / "erp-demo"
ERP_GUIDE = ERP_DEMO_DIR / "guide-utilisateur-nova-erp.md"

app = FastAPI(
    title="Document Knowledge Assistant",
    description="Ask questions in natural language about your PDF and text documents, with cited sources.",
    version="1.0.0",
)


@lru_cache(maxsize=1)
def get_pipeline() -> RagPipeline:
    settings = get_settings()
    embedder = SentenceTransformerEmbedder(settings.embedding_model)
    dimension = embedder.model.get_sentence_embedding_dimension()
    return RagPipeline(settings, embedder, dimension)


@lru_cache(maxsize=1)
def get_feedback_store() -> FeedbackStore:
    return FeedbackStore(get_settings().data_dir / "feedback.jsonl")


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)


class SourceOut(BaseModel):
    number: int
    document: str
    page: int
    score: float
    excerpt: str


class AskResponse(BaseModel):
    answer: str
    mode: str
    sources: List[SourceOut]


class FeedbackRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    answer: str = Field(max_length=10000)
    helpful: bool
    comment: str = Field(default="", max_length=1000)
    sources: List[str] = Field(default_factory=list)


@app.get("/health")
def health() -> dict:
    settings = get_settings()
    return {"status": "ok", "llm": "groq" if settings.groq_api_key else "extractive-only"}


@app.get("/documents")
def list_documents(pipeline: RagPipeline = Depends(get_pipeline)) -> dict:
    return {"documents": [{"name": n, "chunks": c} for n, c in sorted(pipeline.documents().items())]}


@app.post("/documents", status_code=201)
async def upload_document(file: UploadFile = File(...), pipeline: RagPipeline = Depends(get_pipeline)) -> dict:
    content = await file.read()
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File larger than 20 MB.")
    try:
        chunks = pipeline.ingest(file.filename or "document.txt", content)
    except UnsupportedFileError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"document": file.filename, "chunks": chunks}


@app.delete("/documents/{name}")
def delete_document(name: str, pipeline: RagPipeline = Depends(get_pipeline)) -> dict:
    removed = pipeline.delete(name)
    if not removed:
        raise HTTPException(status_code=404, detail="Document not found.")
    return {"document": name, "removed_chunks": removed}


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest, pipeline: RagPipeline = Depends(get_pipeline)) -> AskResponse:
    if not pipeline.documents():
        raise HTTPException(status_code=400, detail="Upload at least one document first.")
    result = pipeline.ask(request.question)
    return AskResponse(answer=result.answer, mode=result.mode,
                       sources=[SourceOut(**s.__dict__) for s in result.sources])


@app.post("/demo/erp", status_code=201)
def load_erp_demo(pipeline: RagPipeline = Depends(get_pipeline)) -> dict:
    """Index the fictional ERP user guide used for the demo."""
    chunks = pipeline.ingest(ERP_GUIDE.name, ERP_GUIDE.read_bytes())
    return {"document": ERP_GUIDE.name, "chunks": chunks}


@app.get("/faq")
def frequent_questions() -> dict:
    return {"questions": json.loads((ERP_DEMO_DIR / "faq.json").read_text(encoding="utf-8"))}


@app.post("/feedback", status_code=201)
def add_feedback(request: FeedbackRequest, store: FeedbackStore = Depends(get_feedback_store)) -> dict:
    return store.add(request.question, request.answer, request.helpful, request.comment, request.sources)


@app.get("/feedback/stats")
def feedback_stats(store: FeedbackStore = Depends(get_feedback_store)) -> dict:
    return store.stats()
