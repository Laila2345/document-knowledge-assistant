"""User feedback (thumbs up / down) on answers, stored as JSON lines to improve the assistant."""

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import List


class FeedbackStore:
    def __init__(self, path: Path):
        self.path = Path(path)
        self._lock = threading.Lock()

    def add(self, question: str, answer: str, helpful: bool, comment: str = "", sources: List[str] = ()) -> dict:
        entry = {
            "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "question": question,
            "answer": answer,
            "helpful": helpful,
            "comment": comment,
            "sources": list(sources),
        }
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as file:
                file.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return entry

    def entries(self) -> List[dict]:
        if not self.path.exists():
            return []
        with self.path.open(encoding="utf-8") as file:
            return [json.loads(line) for line in file if line.strip()]

    def stats(self) -> dict:
        entries = self.entries()
        positive = sum(1 for e in entries if e["helpful"])
        negative = len(entries) - positive
        return {
            "total": len(entries),
            "positive": positive,
            "negative": negative,
            "satisfaction": round(positive / len(entries), 3) if entries else None,
            # Questions answered badly: the starting point to enrich the documentation.
            "to_review": [{"question": e["question"], "comment": e["comment"]}
                          for e in entries if not e["helpful"]][-10:],
        }
