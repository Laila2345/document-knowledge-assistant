"""Sentence embeddings. The model is loaded lazily so the API starts quickly."""

from functools import lru_cache
from typing import List, Protocol

import numpy as np


class Embedder(Protocol):
    def embed(self, texts: List[str]) -> np.ndarray:
        """Return one L2-normalised float32 vector per text."""


class SentenceTransformerEmbedder:
    def __init__(self, model_name: str):
        self.model_name = model_name

    @property
    def model(self):
        return _load_model(self.model_name)

    def dimension(self) -> int:
        # The method was renamed in recent sentence-transformers versions.
        getter = getattr(self.model, "get_embedding_dimension", None) or self.model.get_sentence_embedding_dimension
        return getter()

    def embed(self, texts: List[str]) -> np.ndarray:
        vectors = self.model.encode(texts, batch_size=32, normalize_embeddings=True, show_progress_bar=False)
        return np.asarray(vectors, dtype="float32")


@lru_cache(maxsize=2)
def _load_model(model_name: str):
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(model_name)
