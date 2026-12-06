"""REST API: upload documents, list them, ask questions."""

from functools import lru_cache
from typing import List

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel, Field

from rag.config import get_settings
from rag.embeddings import SentenceTransformerEmbedder
from rag.loaders import UnsupportedFileError
from rag.pipeline import RagPipeline

MAX_UPLOAD_BYTES = 20 * 1024 * 1024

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
