from __future__ import annotations

from pathlib import Path

import numpy as np
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.db import database
from app.routers import files, rag, users
from app.services.vectorstore import VectorStore

settings = get_settings()
app = FastAPI(title="Mongo + FAISS RAG Portal", version="0.1.0")


@app.on_event("startup")
async def startup_event():
    Path(settings.uploads_dir).mkdir(parents=True, exist_ok=True)
    app.state.vector_store = VectorStore(
        settings.faiss_index_path,
        settings.faiss_meta_path,
    )

    chunk_count = await database.chunks.count_documents({})
    vector_store = app.state.vector_store
    if chunk_count and (vector_store.index is None or len(vector_store.ids) != chunk_count):
        chunks = await database.chunks.find({}).to_list(chunk_count)
        embeddings = np.array([chunk["embedding"] for chunk in chunks], dtype="float32")
        chunk_ids = [str(chunk["_id"]) for chunk in chunks]
        vector_store.rebuild(embeddings, chunk_ids)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(files.router, prefix="/api/files", tags=["files"])
app.include_router(users.router, prefix="/api/users", tags=["users"])
app.include_router(rag.router, prefix="/api/rag", tags=["rag"])

static_path = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=static_path), name="static")


@app.get("/", include_in_schema=False)
async def root():
    return FileResponse(static_path / "index.html")

