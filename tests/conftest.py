import hashlib
import re
from dataclasses import replace

import numpy as np
import pytest

from rag.config import Settings
from rag.pipeline import RagPipeline

DIM = 256


class FakeEmbedder:
    """Deterministic bag-of-words embedder: no model download, but similar texts get similar vectors."""

    def embed(self, texts):
        vectors = np.zeros((len(texts), DIM), dtype="float32")
        for row, text in enumerate(texts):
            for word in re.findall(r"\w+", text.lower()):
                if len(word) > 2:
                    vectors[row, int(hashlib.md5(word.encode()).hexdigest(), 16) % DIM] += 1.0
            norm = np.linalg.norm(vectors[row])
            if norm:
                vectors[row] /= norm
        return vectors


@pytest.fixture
def settings(tmp_path):
    return replace(Settings(), data_dir=tmp_path, groq_api_key="", chunk_size=300, chunk_overlap=30, min_score=0.1)


@pytest.fixture
def pipeline(settings):
    return RagPipeline(settings, FakeEmbedder(), DIM)


POLICY = (
    "Remote work policy.\n\n"
    "Employees may work remotely up to two days per week after their trial period. "
    "Requests must be approved by the team manager.\n\n"
    "Equipment. The company provides a laptop and a monthly internet allowance of 20 euros.\n\n"
    "Security. Confidential documents must never be printed at home."
)
