import hashlib
import os
import tempfile
from pathlib import Path
from uuid import uuid4
from typing import BinaryIO

from app.core.config import settings


MAX_UPLOAD_SIZE = 10 * 1024 * 1024
CHUNK_SIZE = 1024 * 1024


def save_document_file(
    file: BinaryIO,
    file_extension: str,
) -> tuple[str, str, int]:
    """
    Save an uploaded document to persistent storage.

    Returns:
        file_path: Absolute path of the saved file.
        file_hash: SHA-256 hash of the file contents.
        file_size: Size of the file in bytes.
    """

    allowed_extensions = {".pdf", ".txt"}

    extension = file_extension.lower()

    if extension not in allowed_extensions:
        raise ValueError("Only PDF and TXT files are allowed")

    storage_dir = Path(settings.file_storage_path)
    storage_dir.mkdir(parents=True, exist_ok=True)

    file_hash = hashlib.sha256()
    file_size = 0
    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=storage_dir,
            suffix=".tmp",
            delete=False,
        ) as temp_file:

            temp_path = Path(temp_file.name)

            while True:
                chunk = file.read(CHUNK_SIZE)

                if not chunk:
                    break

                file_size += len(chunk)

                if file_size > MAX_UPLOAD_SIZE:
                    raise ValueError(
                        "File size exceeds the 10 MiB limit"
                    )

                file_hash.update(chunk)
                temp_file.write(chunk)

        if file_size == 0:
            raise ValueError("Uploaded file is empty")

        final_path = storage_dir / f"{uuid4().hex}{extension}"

        os.replace(temp_path, final_path)

        return (
            str(final_path.resolve()),
            file_hash.hexdigest(),
            file_size,
        )

    except Exception:
        if temp_path is not None and temp_path.exists():
            temp_path.unlink()

        raise