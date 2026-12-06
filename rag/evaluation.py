"""Retrieval evaluation on annotated questions.

Each case gives a question and a text fragment that a correct source passage must contain.
Metrics:
- hit rate @k: share of questions for which a passage containing the expected fragment is among the k sources;
- MRR (mean reciprocal rank): 1 if that passage is first, 1/2 if second, ... averaged over the questions.
"""

import json
from pathlib import Path
from typing import List

from .pipeline import RagPipeline


def load_cases(path: Path) -> List[dict]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _normalize(text: str) -> str:
    return " ".join(text.lower().replace("’", "'").split())


def evaluate(pipeline: RagPipeline, cases: List[dict], k: int = 4) -> dict:
    details = []
    for case in cases:
        sources = pipeline.retrieve(case["question"], k)
        expected = _normalize(case["expected"])
        rank = next((s.number for s in sources if expected in _normalize(s.excerpt)), None)
        details.append({"question": case["question"], "expected": case["expected"], "rank": rank,
                        "top_score": sources[0].score if sources else None})
    found = [d for d in details if d["rank"]]
    return {
        "questions": len(details),
        "k": k,
        "hit_rate": round(len(found) / len(details), 3) if details else 0.0,
        "mrr": round(sum(1 / d["rank"] for d in found) / len(details), 3) if details else 0.0,
        "details": details,
    }


def format_report(report: dict) -> str:
    lines = [f"{'Rang':>4}  {'Score':>5}  Question", "-" * 70]
    for d in report["details"]:
        rank = str(d["rank"]) if d["rank"] else "-"
        score = f"{d['top_score']:.2f}" if d["top_score"] is not None else "  -  "
        lines.append(f"{rank:>4}  {score:>5}  {d['question']}")
    lines.append("-" * 70)
    lines.append(f"Hit rate@{report['k']}: {report['hit_rate']:.0%}   MRR: {report['mrr']:.2f}   "
                 f"({report['questions']} questions)")
    return "\n".join(lines)
