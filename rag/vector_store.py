"""FAISS index (cosine similarity on normalised vectors) with chunk metadata, persisted on disk."""

import json
from dataclasses import asdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import faiss
import numpy as np

from .chunking import Chunk


class VectorStore:
    INDEX_FILE = "index.faiss"
    META_FILE = "chunks.json"

    def __init__(self, dimension: int, directory: Optional[Path] = None):
        self.dimension = dimension
        self.directory = directory
        self.index = faiss.IndexFlatIP(dimension)
        self.chunks: List[Chunk] = []

    # --- persistence -------------------------------------------------------------------------
    @classmethod
    def load_or_create(cls, dimension: int, directory: Path) -> "VectorStore":
        store = cls(dimension, directory)
        index_path, meta_path = directory / cls.INDEX_FILE, directory / cls.META_FILE
        if index_path.exists() and meta_path.exists():
            store.index = faiss.read_index(str(index_path))
            store.chunks = [Chunk(**c) for c in json.loads(meta_path.read_text(encoding="utf-8"))]
        return store

    def save(self) -> None:
        if self.directory is None:
            return
        self.directory.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.index, str(self.directory / self.INDEX_FILE))
        (self.directory / self.META_FILE).write_text(
            json.dumps([asdict(c) for c in self.chunks], ensure_ascii=False), encoding="utf-8"
        )

    # --- operations --------------------------------------------------------------------------
    def add(self, chunks: List[Chunk], vectors: np.ndarray) -> None:
        if len(chunks) != len(vectors):
            raise ValueError("chunks and vectors must have the same length")
        if len(chunks):
            self.index.add(np.ascontiguousarray(vectors, dtype="float32"))
            self.chunks.extend(chunks)

    def search(self, query_vector: np.ndarray, k: int) -> List[Tuple[Chunk, float]]:
        if not self.chunks:
            return []
        k = min(k, len(self.chunks))
        scores, ids = self.index.search(np.ascontiguousarray(query_vector.reshape(1, -1), dtype="float32"), k)
        return [(self.chunks[i], float(s)) for i, s in zip(ids[0], scores[0]) if i != -1]

    def remove_document(self, document: str) -> int:
        """Rebuild the index without `document`, reusing the stored vectors (no re-embedding)."""
        if not self.chunks:
            return 0
        vectors = self.index.reconstruct_n(0, self.index.ntotal)
        keep = [i for i, c in enumerate(self.chunks) if c.document != document]
        removed = len(self.chunks) - len(keep)
        kept_chunks = [self.chunks[i] for i in keep]
        self.index = faiss.IndexFlatIP(self.dimension)
        self.chunks = []
        self.add(kept_chunks, vectors[keep] if keep else np.empty((0, self.dimension), dtype="float32"))
        return removed

    def documents(self) -> Dict[str, int]:
        counts: Dict[str, int] = {}
        for c in self.chunks:
            counts[c.document] = counts.get(c.document, 0) + 1
        return counts
