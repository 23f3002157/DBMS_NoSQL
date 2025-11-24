from __future__ import annotations

from io import BytesIO
from pathlib import Path

from fastapi import HTTPException, UploadFile
from PyPDF2 import PdfReader


async def read_file_payload(upload: UploadFile) -> tuple[bytes, str]:
    content = await upload.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    suffix = Path(upload.filename or "").suffix.lower()
    text = _extract_text(content, suffix)
    if not text.strip():
        raise HTTPException(
            status_code=400,
            detail="Unable to extract textual content from this file.",
        )
    return content, text


def _extract_text(raw: bytes, suffix: str) -> str:
    if suffix == ".pdf":
        reader = PdfReader(BytesIO(raw))
        return "\n".join(page.extract_text() or "" for page in reader.pages)

    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1", errors="ignore")

