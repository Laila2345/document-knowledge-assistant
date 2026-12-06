"""Split pages into overlapping chunks that keep track of their source.

Markdown headings are used as section boundaries, and each chunk starts with the titles of the
section it comes from (e.g. "Guide > 7. Facturation"). A short passage like "create a credit note
from the original invoice" is then easier to match with a question about invoices.
"""

import re
from dataclasses import dataclass
from typing import List, Tuple

from langchain_text_splitters import RecursiveCharacterTextSplitter

from .loaders import Page


@dataclass
class Chunk:
    text: str
    document: str
    page: int
    chunk_id: str


HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")


def split_sections(text: str) -> List[Tuple[str, str]]:
    """Return (heading path, body) pairs; text without Markdown headings is a single section."""
    sections: List[Tuple[str, str]] = []
    path: List[Tuple[int, str]] = []
    body: List[str] = []

    def flush():
        content = "\n".join(body).strip()
        if content:
            sections.append((" > ".join(title for _, title in path), content))
        body.clear()

    for line in text.splitlines():
        match = HEADING.match(line)
        if match:
            flush()
            level = len(match.group(1))
            path = [(lvl, title) for lvl, title in path if lvl < level] + [(level, match.group(2))]
        else:
            body.append(line)
    flush()
    return sections


def split_pages(document: str, pages: List[Page], chunk_size: int = 800, chunk_overlap: int = 120) -> List[Chunk]:
    chunks: List[Chunk] = []
    for page in pages:
        i = 0
        for heading, content in split_sections(page.text):
            size = max(chunk_size - len(heading) - 1, chunk_size // 2) if heading else chunk_size
            splitter = RecursiveCharacterTextSplitter(
                chunk_size=size,
                chunk_overlap=min(chunk_overlap, size // 4),
                separators=["\n\n", "\n", ". ", " ", ""],
            )
            for piece in splitter.split_text(content):
                piece = piece.strip()
                if piece:
                    text = f"{heading}\n{piece}" if heading else piece
                    chunks.append(Chunk(text=text, document=document, page=page.page,
                                        chunk_id=f"{document}:p{page.page}:{i}"))
                    i += 1
    return chunks
