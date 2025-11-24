from fastapi import APIRouter, Depends, Request

from app.db import get_db
from app.schemas import RAGAnswer, RAGQuery
from app.services.rag import answer_question

router = APIRouter()


@router.post("/", response_model=RAGAnswer)
async def ask_question(payload: RAGQuery, request: Request, db=Depends(get_db)):
    vector_store = request.app.state.vector_store
    result = await answer_question(payload.question, db, vector_store)
    return RAGAnswer(**result)

