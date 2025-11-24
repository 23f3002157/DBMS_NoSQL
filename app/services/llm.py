from __future__ import annotations

from typing import List, Sequence

import httpx
from fastapi import HTTPException

from app.config import get_settings

settings = get_settings()
LLM_ENDPOINT = "https://aipipe.org/openai/v1/chat/completions"


async def call_llm(context_snippets: Sequence[str], question: str) -> str:
    if not settings.aipipe_api_key:
        raise HTTPException(
            status_code=500,
            detail="Missing AIPIPE_API_KEY environment variable.",
        )

    system_prompt = (
        "You are a helpful assistant that answers questions using the provided "
        "context. Quote the context when relevant and state when you are unsure."
    )
    context_block = "\n\n".join(
        f"Source {idx+1}:\n{snippet}" for idx, snippet in enumerate(context_snippets)
    )
    messages: List[dict] = [
        {"role": "system", "content": system_prompt},
        {
            "role": "user",
            "content": f"Context:\n{context_block}\n\nQuestion: {question}",
        },
    ]

    payload = {
        "model": "gpt-4o-mini",
        "messages": messages,
        "temperature": 0.2,
    }

    headers = {
        "Authorization": f"Bearer {settings.aipipe_api_key}",
        "Content-Type": "application/json",
    }

    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(LLM_ENDPOINT, headers=headers, json=payload)

    if response.status_code >= 400:
        raise HTTPException(
            status_code=502,
            detail=f"LLM provider error: {response.text}",
        )

    data = response.json()
    try:
        return data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise HTTPException(status_code=502, detail="Malformed LLM response.") from exc

