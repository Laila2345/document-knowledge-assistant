"""Text extraction from PDF, Markdown and plain-text files, page by page."""

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import List

from pypdf import PdfReader

SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md"}


@dataclass
class Page:
    text: str
    page: int  # 1-based page number (always 1 for text files)


class UnsupportedFileError(ValueError):
    pass


def load_bytes(filename: str, content: bytes) -> List[Page]:
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise UnsupportedFileError(f"Unsupported file type '{suffix}'. Use PDF, TXT or MD.")

    if suffix == ".pdf":
        reader = PdfReader(BytesIO(content))
        pages = [Page(text=(p.extract_text() or "").strip(), page=i + 1) for i, p in enumerate(reader.pages)]
    else:
        pages = [Page(text=content.decode("utf-8", errors="replace").strip(), page=1)]

    pages = [p for p in pages if p.text]
    if not pages:
        raise UnsupportedFileError("No text could be extracted (scanned PDFs need OCR first).")
    return pages


def load_file(path: Path) -> List[Page]:
    return load_bytes(path.name, path.read_bytes())
