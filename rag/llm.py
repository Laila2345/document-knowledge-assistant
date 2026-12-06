"""Answer generation with Groq (OpenAI-compatible API), standard library only."""

import json
import logging
import urllib.error
import urllib.request
from typing import Optional

logger = logging.getLogger(__name__)

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

SYSTEM_PROMPT = (
    "You answer questions using ONLY the numbered context passages provided. "
    "Cite the passages you use with their number in square brackets, e.g. [1] or [2][3]. "
    "If the context does not contain the answer, say that the documents do not contain this information. "
    "Answer in the language of the question."
)


def generate(question: str, context: str, api_key: str, model: str, timeout: float = 30.0) -> Optional[str]:
    if not api_key:
        return None
    payload = {
        "model": model,
        "temperature": 0.1,
        "max_tokens": 600,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"},
        ],
    }
    request = urllib.request.Request(
        GROQ_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = json.loads(response.read().decode("utf-8"))
        return body["choices"][0]["message"]["content"].strip()
    except (urllib.error.URLError, TimeoutError, KeyError, IndexError, json.JSONDecodeError) as exc:
        logger.warning("LLM call failed, falling back to extractive answer: %s", exc)
        return None
