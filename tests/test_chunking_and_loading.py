import pytest

from rag.chunking import split_pages, split_sections
from rag.loaders import Page, UnsupportedFileError, load_bytes


def test_text_file_is_one_page():
    pages = load_bytes("notes.md", "# Title\n\nSome content".encode())
    assert len(pages) == 1 and pages[0].page == 1


def test_unsupported_extension_is_rejected():
    with pytest.raises(UnsupportedFileError):
        load_bytes("image.png", b"\x89PNG")


def test_empty_file_is_rejected():
    with pytest.raises(UnsupportedFileError):
        load_bytes("empty.txt", b"   ")


def test_chunks_respect_size_and_keep_page_numbers():
    text = " ".join(f"word{i}" for i in range(400))
    chunks = split_pages("doc.txt", [Page(text=text, page=3)], chunk_size=200, chunk_overlap=20)
    assert len(chunks) > 1
    assert all(len(c.text) <= 200 for c in chunks)
    assert all(c.page == 3 and c.document == "doc.txt" for c in chunks)
    assert len({c.chunk_id for c in chunks}) == len(chunks)


def test_markdown_sections_become_chunk_headers():
    text = "# Guide\n\nIntro.\n\n## Billing\n\nCreate a credit note.\n\n## Stock\n\nCount every month."
    assert split_sections(text) == [("Guide", "Intro."), ("Guide > Billing", "Create a credit note."),
                                    ("Guide > Stock", "Count every month.")]
    chunks = split_pages("guide.md", [Page(text=text, page=1)])
    assert [c.text for c in chunks][1] == "Guide > Billing\nCreate a credit note."
