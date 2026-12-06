"""Evaluate retrieval quality on the ERP demo guide with the real embedding model.

Usage:  python scripts/evaluate.py [--min-hit-rate 0.8]
"""

import argparse
import sys
import tempfile
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rag.config import get_settings  # noqa: E402
from rag.embeddings import SentenceTransformerEmbedder  # noqa: E402
from rag.evaluation import evaluate, format_report, load_cases  # noqa: E402
from rag.pipeline import RagPipeline  # noqa: E402

DEMO = Path(__file__).resolve().parents[1] / "data" / "erp-demo"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--min-hit-rate", type=float, default=0.0, help="fail if the hit rate is lower")
    parser.add_argument("-k", type=int, default=4)
    args = parser.parse_args()

    with tempfile.TemporaryDirectory() as tmp:
        settings = replace(get_settings(), data_dir=Path(tmp), groq_api_key="")
        embedder = SentenceTransformerEmbedder(settings.embedding_model)
        pipeline = RagPipeline(settings, embedder, embedder.model.get_sentence_embedding_dimension())
        guide = DEMO / "guide-utilisateur-nova-erp.md"
        pipeline.ingest(guide.name, guide.read_bytes())
        report = evaluate(pipeline, load_cases(DEMO / "evaluation.json"), args.k)

    print(format_report(report))
    if report["hit_rate"] < args.min_hit_rate:
        print(f"Hit rate below {args.min_hit_rate:.0%}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
