def validate_document_content(
    file,
    file_extension: str,
) -> None:
    """
    Validate uploaded document content against its extension.
    """

    extension = file_extension.lower()

    file.seek(0)
    content = file.read(8)
    file.seek(0)

    if extension == ".pdf":
        if not content.startswith(b"%PDF-"):
            raise ValueError("Invalid PDF file content")

    elif extension == ".txt":
        try:
            while True:
                chunk = file.read(1024 * 1024)

                if not chunk:
                    break

                chunk.decode("utf-8")

        except UnicodeDecodeError as exc:
            raise ValueError(
                "TXT file must contain valid UTF-8 text"
                ) from exc

        finally:
            file.seek(0)

    else:
        raise ValueError("Only PDF and TXT files are allowed")