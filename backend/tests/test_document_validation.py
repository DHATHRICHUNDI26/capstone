from io import BytesIO

import pytest

from app.services.document_validation import validate_document_content


def test_valid_pdf():
    file = BytesIO(b"%PDF-1.7 test content")

    validate_document_content(file, ".pdf")

    assert file.tell() == 0


def test_invalid_pdf():
    file = BytesIO(b"This is not a PDF")

    with pytest.raises(ValueError, match="Invalid PDF"):
        validate_document_content(file, ".pdf")

    assert file.tell() == 0


def test_valid_txt():
    file = BytesIO("Hello, this is a valid text file.".encode("utf-8"))

    validate_document_content(file, ".txt")

    assert file.tell() == 0


def test_invalid_utf8_txt():
    file = BytesIO(b"\xff\xfe\xfa")

    with pytest.raises(ValueError, match="valid UTF-8"):
        validate_document_content(file, ".txt")

    assert file.tell() == 0


def test_unsupported_extension():
    file = BytesIO(b"Some content")

    with pytest.raises(ValueError, match="Only PDF and TXT"):
        validate_document_content(file, ".docx")


def test_file_pointer_reset_after_validation():
    file = BytesIO(b"Valid UTF-8 content")

    file.seek(5)

    validate_document_content(file, ".txt")

    assert file.tell() == 0