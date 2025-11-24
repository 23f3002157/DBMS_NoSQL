from __future__ import annotations

from datetime import datetime
from io import BytesIO
from typing import List

import numpy as np
from bson import ObjectId
from bson.errors import InvalidId
def _parse_object_id(id_str: str) -> ObjectId:
    try:
        return ObjectId(id_str)
    except InvalidId:
        raise HTTPException(status_code=400, detail="Invalid identifier.")

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi import Request
from motor.motor_asyncio import AsyncIOMotorGridFSBucket

from app.config import get_settings
from app.db import get_db
from app.schemas import FileOut, FileUpdate
from app.services.chunker import chunk_text
from app.services.embeddings import embed_texts
from app.services.file_processor import read_file_payload

router = APIRouter()
settings = get_settings()


def serialize_file(doc) -> FileOut:
    return FileOut(
        id=str(doc["_id"]),
        filename=doc["filename"],
        description=doc.get("description"),
        content_type=doc["content_type"],
        size=doc["size"],
        uploaded_at=doc["uploaded_at"],
    )


@router.get("/", response_model=List[FileOut])
async def list_files(db=Depends(get_db)):
    cursor = db.files.find().sort("uploaded_at", -1)
    docs = await cursor.to_list(length=500)
    return [serialize_file(doc) for doc in docs]


@router.get("/{file_id}", response_model=FileOut)
async def get_file(file_id: str, db=Depends(get_db)):
    doc = await db.files.find_one({"_id": _parse_object_id(file_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="File not found.")
    return serialize_file(doc)


@router.post("/", response_model=FileOut)
async def upload_file(
    request: Request,
    file: UploadFile = File(...),
    description: str | None = Form(None),
    db=Depends(get_db),
):
    content, text = await read_file_payload(file)
    chunks = chunk_text(text, settings.chunk_size, settings.chunk_overlap)
    if not chunks:
        raise HTTPException(status_code=400, detail="No textual content to index.")

    embeddings = embed_texts(chunks)
    gridfs_bucket = AsyncIOMotorGridFSBucket(db)
    gridfs_id = await gridfs_bucket.upload_from_stream(
        file.filename,
        BytesIO(content),
        metadata={"content_type": file.content_type},
    )

    file_doc = {
        "filename": file.filename,
        "description": description,
        "content_type": file.content_type or "application/octet-stream",
        "size": len(content),
        "uploaded_at": datetime.utcnow(),
        "grid_id": gridfs_id,
    }
    result = await db.files.insert_one(file_doc)
    file_id = result.inserted_id

    chunk_docs = []
    for idx, chunk in enumerate(chunks):
        chunk_docs.append(
            {
                "file_id": file_id,
                "file_name": file.filename,
                "chunk_index": idx,
                "text": chunk,
                "embedding": embeddings[idx].tolist(),
            }
        )
    chunk_result = await db.chunks.insert_many(chunk_docs)

    vector_store = request.app.state.vector_store
    vector_store.add(embeddings.astype("float32"), [str(_id) for _id in chunk_result.inserted_ids])

    file_doc["_id"] = file_id
    return serialize_file(file_doc)


@router.put("/{file_id}", response_model=FileOut)
async def update_file(file_id: str, payload: FileUpdate, db=Depends(get_db)):
    doc = await db.files.find_one({"_id": _parse_object_id(file_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="File not found.")

    updates = {}
    if payload.filename:
        updates["filename"] = payload.filename
        await db.chunks.update_many(
            {"file_id": doc["_id"]},
            {"$set": {"file_name": payload.filename}},
        )
    if payload.description is not None:
        updates["description"] = payload.description

    if updates:
        await db.files.update_one({"_id": doc["_id"]}, {"$set": updates})
        doc.update(updates)

    return serialize_file(doc)


@router.delete("/{file_id}")
async def delete_file(request: Request, file_id: str, db=Depends(get_db)):
    doc = await db.files.find_one({"_id": _parse_object_id(file_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="File not found.")

    gridfs_bucket = AsyncIOMotorGridFSBucket(db)
    await gridfs_bucket.delete(doc["grid_id"])
    await db.files.delete_one({"_id": doc["_id"]})
    await db.chunks.delete_many({"file_id": doc["_id"]})

    remaining_chunks = await db.chunks.find({}).to_list(None)
    vector_store = request.app.state.vector_store
    if remaining_chunks:
        embeddings = np.array([chunk["embedding"] for chunk in remaining_chunks], dtype="float32")
        chunk_ids = [str(chunk["_id"]) for chunk in remaining_chunks]
        vector_store.rebuild(embeddings, chunk_ids)
    else:
        vector_store.rebuild(np.empty((0, 0), dtype="float32"), [])

    return {"status": "deleted"}

