from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.dependencies import get_pipeline
from app.rag.models import RAGResponse
from app.rag.pipeline import RAGPipeline

router = APIRouter()


class ChatRequest(BaseModel):
    message: str


@router.post("/api/chat", response_model=RAGResponse)
def chat(request: ChatRequest, pipeline: RAGPipeline = Depends(get_pipeline)) -> RAGResponse:
    return pipeline.answer(request.message)
