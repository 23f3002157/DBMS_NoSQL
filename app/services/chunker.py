from __future__ import annotations

from typing import List


def chunk_text(
    text: str,
    chunk_size: int,
    overlap: int,
) -> List[str]:
    cleaned = " ".join(text.split())
    if not cleaned:
        return []

    chunks: List[str] = []
    start = 0
    length = len(cleaned)

    while start < length:
        end = min(start + chunk_size, length)
        chunks.append(cleaned[start:end])
        start += chunk_size - overlap if chunk_size > overlap else chunk_size

    return chunks

