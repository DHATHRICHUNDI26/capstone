from pathlib import Path

from pypdf import PdfReader


def extract_document_pages(
    file_path: str,
    file_type: str,
) -> list[tuple[int | None, str]]:
    """
    Extract document text while preserving PDF page numbers.

    TXT documents have no page numbers, so their page number is None.
    PDF page numbers are 1-based.
    """
    path = Path(file_path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError("Document file not found.")

    extension = file_type.lower()

    if extension == ".txt":
        text = path.read_text(encoding="utf-8")

        if not text.strip():
            raise ValueError("No extractable text found in document.")

        return [(None, text)]

    if extension == ".pdf":
        reader = PdfReader(str(path))

        if reader.is_encrypted:
            raise ValueError("Encrypted PDF documents are not supported.")

        extracted_pages = []

        for page_number, page in enumerate(reader.pages, start=1):
            page_text = page.extract_text()

            if page_text and page_text.strip():
                extracted_pages.append((page_number, page_text))

        if not extracted_pages:
            raise ValueError("No extractable text found in document.")

        return extracted_pages

    raise ValueError("Only PDF and TXT files are supported.")


def extract_document_text(
    file_path: str,
    file_type: str,
) -> str:
    """
    Extract and combine text from a PDF or TXT document.
    """
    pages = extract_document_pages(file_path, file_type)

    text = "\n".join(page_text for _, page_text in pages)

    if not text.strip():
        raise ValueError("No extractable text found in document.")

    return text