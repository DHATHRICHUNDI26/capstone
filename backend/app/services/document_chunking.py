from app.core.config import settings


def chunk_document_text(text: str) -> list[str]:
    """
    Split text into overlapping character-based chunks.
    """
    if not text or not text.strip():
        raise ValueError("Document text cannot be empty.")

    chunk_size = settings.document_chunk_size
    overlap = settings.document_chunk_overlap

    if chunk_size <= 0:
        raise ValueError("Chunk size must be greater than zero.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(
            "Chunk overlap must be non-negative and smaller than chunk size."
        )

    text = text.strip()

    chunks = []
    start = 0
    text_length = len(text)
    step = chunk_size - overlap

    while start < text_length:
        end = min(start + chunk_size, text_length)
        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end == text_length:
            break

        start += step

    return chunks


def chunk_document_pages(
    pages: list[tuple[int | None, str]],
) -> list[tuple[int | None, str]]:
    """
    Split extracted pages into chunks while preserving page numbers.

    Chunks are generated independently for each page.
    """
    if not pages:
        raise ValueError("Document pages cannot be empty.")

    page_chunks = []

    for page_number, page_text in pages:
        if not page_text or not page_text.strip():
            continue

        chunks = chunk_document_text(page_text)

        for chunk in chunks:
            page_chunks.append((page_number, chunk))

    if not page_chunks:
        raise ValueError("No document chunks were generated.")

    return page_chunks