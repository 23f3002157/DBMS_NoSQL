from __future__ import annotations

import json
from pathlib import Path
from typing import List, Sequence, Tuple

import faiss
import numpy as np


class VectorStore:
    def __init__(self, index_path: str, meta_path: str):
        self.index_path = Path(index_path)
        self.meta_path = Path(meta_path)
        self.index: faiss.Index | None = None
        self.ids: List[str] = []
        self._load()

    def _init_index(self, dim: int):
        self.index = faiss.IndexFlatIP(dim)

    def _load(self):
        if self.index_path.exists() and self.meta_path.exists():
            self.index = faiss.read_index(str(self.index_path))
            with self.meta_path.open("r", encoding="utf-8") as fp:
                self.ids = json.load(fp)

    def _persist(self):
        if self.index is None:
            return
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.index, str(self.index_path))
        with self.meta_path.open("w", encoding="utf-8") as fp:
            json.dump(self.ids, fp)

    def add(self, embeddings: np.ndarray, chunk_ids: Sequence[str]):
        if embeddings.size == 0:
            return

        dim = embeddings.shape[1]
        if self.index is None:
            self._init_index(dim)

        if self.index.d != dim:
            raise ValueError("Embedding dimension mismatch for FAISS index.")

        self.index.add(embeddings.astype("float32"))
        self.ids.extend(chunk_ids)
        self._persist()

    def search(self, query_embedding: np.ndarray, k: int) -> List[Tuple[str, float]]:
        if self.index is None or not self.ids:
            return []
        query = np.array([query_embedding]).astype("float32")
        scores, idxs = self.index.search(query, min(k, len(self.ids)))
        hits: List[Tuple[str, float]] = []
        for score, idx in zip(scores[0], idxs[0]):
            if idx == -1:
                continue
            hits.append((self.ids[idx], float(score)))
        return hits

    def rebuild(self, embeddings: np.ndarray, chunk_ids: Sequence[str]):
        if embeddings.size == 0:
            self.index = None
            self.ids = []
        else:
            dim = embeddings.shape[1]
            self._init_index(dim)
            self.index.add(embeddings.astype("float32"))
            self.ids = list(chunk_ids)
        self._persist()

