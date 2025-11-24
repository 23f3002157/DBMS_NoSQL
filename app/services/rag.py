from __future__ import annotations

from typing import List

from bson import ObjectId
from fastapi import HTTPException

from app.config import get_settings
from app.services.embeddings import embed_text
from app.services.llm import call_llm
from app.services.vectorstore import VectorStore

settings = get_settings()


async def answer_question(question: str, db, vector_store: VectorStore):
    query_embedding = embed_text(question)
    hits = vector_store.search(query_embedding, settings.top_k)
    if not hits:
        raise HTTPException(
            status_code=404,
            detail="Knowledge base is empty. Upload files first.",
        )

    chunk_ids = [ObjectId(chunk_id) for chunk_id, _ in hits]
    chunks = await db.chunks.find({"_id": {"$in": chunk_ids}}).to_list(len(chunk_ids))
    chunk_map = {str(chunk["_id"]): chunk for chunk in chunks}

    ordered_contexts: List[str] = []
    sources: List[str] = []
    for chunk_id, score in hits:
        chunk = chunk_map.get(chunk_id)
        if not chunk:
            continue
        ordered_contexts.append(chunk["text"])
        sources.append(f"{chunk.get('file_name', 'file')} (score {score:.2f})")

    if not ordered_contexts:
        raise HTTPException(
            status_code=404,
            detail="Chunks were not found for retrieved identifiers.",
        )

    answer = await call_llm(ordered_contexts, question)
    return {"answer": answer, "sources": sources}

