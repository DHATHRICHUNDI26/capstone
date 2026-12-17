import hashlib
from io import BytesIO

import pytest

from app.services.document_storage import (
    MAX_UPLOAD_SIZE,
    save_document_file,
)


@pytest.fixture
def storage_path(tmp_path, monkeypatch):
    from app.services import document_storage

    monkeypatch.setattr(
        document_storage.settings,
        "file_storage_path",
        str(tmp_path),
    )

    return tmp_path


@pytest.mark.parametrize("extension", [".pdf", ".txt"])
def test_save_document_success(storage_path, extension):
    content = b"Test document content"

    file_path, file_hash, file_size = save_document_file(
        BytesIO(content),
        extension,
    )

    from pathlib import Path

    saved_file = Path(file_path)

    assert saved_file.exists()
    assert saved_file.parent == storage_path
    assert saved_file.suffix == extension
    assert saved_file.read_bytes() == content
    assert file_hash == hashlib.sha256(content).hexdigest()
    assert file_size == len(content)


def test_reject_unsupported_extension(storage_path):
    with pytest.raises(ValueError, match="Only PDF and TXT"):
        save_document_file(
            BytesIO(b"test content"),
            ".docx",
        )

    assert list(storage_path.iterdir()) == []


def test_reject_empty_file(storage_path):
    with pytest.raises(ValueError, match="empty"):
        save_document_file(
            BytesIO(b""),
            ".txt",
        )

    assert list(storage_path.iterdir()) == []


def test_reject_file_larger_than_10_mib(storage_path):
    content = BytesIO(b"A" * (MAX_UPLOAD_SIZE + 1))

    with pytest.raises(ValueError, match="10 MiB"):
        save_document_file(content, ".txt")

    assert list(storage_path.iterdir()) == []


def test_file_exactly_10_mib_is_accepted(storage_path):
    content = b"A" * MAX_UPLOAD_SIZE

    file_path, file_hash, file_size = save_document_file(
        BytesIO(content),
        ".txt",
    )

    from pathlib import Path

    assert Path(file_path).exists()
    assert file_size == MAX_UPLOAD_SIZE
    assert file_hash == hashlib.sha256(content).hexdigest()