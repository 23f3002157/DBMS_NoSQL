from functools import lru_cache
from typing import List

import numpy as np
from sentence_transformers import SentenceTransformer

from app.config import get_settings

settings = get_settings()


@lru_cache
def get_model():
    return SentenceTransformer(settings.embedding_model_name)


def embed_texts(texts: List[str]) -> np.ndarray:
    model = get_model()
    return np.array(model.encode(texts, normalize_embeddings=True))


def embed_text(text: str) -> np.ndarray:
    return embed_texts([text])[0]

