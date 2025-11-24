from __future__ import annotations

from datetime import datetime
from typing import List

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Depends, HTTPException

from app.db import get_db
from app.schemas import UserCreate, UserOut, UserUpdate

router = APIRouter()


def _parse_id(value: str) -> ObjectId:
    try:
        return ObjectId(value)
    except InvalidId:
        raise HTTPException(status_code=400, detail="Invalid identifier.")


def _serialize(doc) -> UserOut:
    return UserOut(
        id=str(doc["_id"]),
        name=doc["name"],
        email=doc["email"],
        role=doc["role"],
        created_at=doc["created_at"],
    )


@router.get("/", response_model=List[UserOut])
async def list_users(db=Depends(get_db)):
    docs = await db.users.find().sort("created_at", -1).to_list(500)
    return [_serialize(doc) for doc in docs]


@router.post("/", response_model=UserOut)
async def create_user(payload: UserCreate, db=Depends(get_db)):
    if await db.users.find_one({"email": payload.email}):
        raise HTTPException(status_code=400, detail="Email already exists.")

    doc = payload.model_dump()
    doc["created_at"] = datetime.utcnow()
    result = await db.users.insert_one(doc)
    doc["_id"] = result.inserted_id
    return _serialize(doc)


@router.put("/{user_id}", response_model=UserOut)
async def update_user(user_id: str, payload: UserUpdate, db=Depends(get_db)):
    doc = await db.users.find_one({"_id": _parse_id(user_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="User not found.")

    updates = {
        key: value
        for key, value in payload.model_dump(exclude_unset=True).items()
        if value is not None
    }
    if updates:
        await db.users.update_one({"_id": doc["_id"]}, {"$set": updates})
        doc.update(updates)
    return _serialize(doc)


@router.delete("/{user_id}")
async def delete_user(user_id: str, db=Depends(get_db)):
    result = await db.users.delete_one({"_id": _parse_id(user_id)})
    if not result.deleted_count:
        raise HTTPException(status_code=404, detail="User not found.")
    return {"status": "deleted"}

