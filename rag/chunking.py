"""Split pages into overlapping chunks that keep track of their source."""

from dataclasses import dataclass
from typing import List

from langchain_text_splitters import RecursiveCharacterTextSplitter

from .loaders import Page


@dataclass
class Chunk:
    text: str
    document: str
    page: int
    chunk_id: str


def split_pages(document: str, pages: List[Page], chunk_size: int = 800, chunk_overlap: int = 120) -> List[Chunk]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks: List[Chunk] = []
    for page in pages:
        for i, piece in enumerate(splitter.split_text(page.text)):
            piece = piece.strip()
            if piece:
                chunks.append(Chunk(text=piece, document=document, page=page.page,
                                    chunk_id=f"{document}:p{page.page}:{i}"))
    return chunks
