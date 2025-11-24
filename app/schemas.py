from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class FileBase(BaseModel):
    description: Optional[str] = None


class FileCreate(FileBase):
    pass


class FileUpdate(FileBase):
    filename: Optional[str] = Field(None, min_length=1)


class FileOut(FileBase):
    id: str
    filename: str
    content_type: str
    size: int
    uploaded_at: datetime

    class Config:
        from_attributes = True


class UserBase(BaseModel):
    name: str
    email: str
    role: str


class UserCreate(UserBase):
    pass


class UserUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    role: Optional[str] = None


class UserOut(UserBase):
    id: str
    created_at: datetime

    class Config:
        from_attributes = True


class RAGQuery(BaseModel):
    question: str = Field(..., min_length=4)


class RAGAnswer(BaseModel):
    answer: str
    sources: List[str]

