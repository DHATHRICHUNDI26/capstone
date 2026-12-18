import pytest

from app.services.document_chunking import (
    chunk_document_pages,
)


def test_preserves_pdf_page_numbers():
    pages = [
        (1, "First page content."),
        (2, "Second page content."),
    ]
    result = chunk_document_pages(pages)
    assert result == [
        (1, "First page content."),
        (2, "Second page content."),
    ]
def test_txt_chunks_have_no_page_number():
    pages = [
        (None, "Text document content."),
    ]
    result = chunk_document_pages(pages)
    assert result == [
        (None, "Text document content."),
    ]
def test_generates_multiple_chunks_for_one_page(monkeypatch):
    from app.services import document_chunking
    monkeypatch.setattr(
        document_chunking,
        "chunk_document_text",
        lambda text: ["First chunk.", "Second chunk."],
    )
    result = chunk_document_pages([
        (3, "Long page content."),
    ])
    assert result == [
        (3, "First chunk."),
        (3, "Second chunk."),
    ]
def test_empty_pages_are_rejected():
    with pytest.raises(ValueError, match="pages cannot be empty"):
        chunk_document_pages([])
def test_pages_without_extractable_text_are_rejected():
    with pytest.raises(ValueError, match="No document chunks"):
        chunk_document_pages([
            (1, " "),
            (2, ""),
        ])
