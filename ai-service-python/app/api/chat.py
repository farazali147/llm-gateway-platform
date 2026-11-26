import logging

from fastapi import APIRouter, Depends, Header, HTTPException

from app.api.dto import ChatRequest, ChatResponseDTO, SourceDTO
from app.config import settings
from app.dependencies import get_pipeline
from app.rag.pipeline import RAGPipeline

logger = logging.getLogger(__name__)
router = APIRouter()


def verify_internal_key(x_internal_service_key: str | None = Header(default=None)) -> None:
    if not settings.internal_service_key or x_internal_service_key != settings.internal_service_key:
        raise HTTPException(status_code=401, detail="Invalid internal service key")


@router.post(
    "/internal/chat",
    response_model=ChatResponseDTO,
    dependencies=[Depends(verify_internal_key)],
)
def chat(request: ChatRequest, pipeline: RAGPipeline = Depends(get_pipeline)) -> ChatResponseDTO:
    try:
        result = pipeline.answer(request.message)
    except Exception:
        # Never leak internal RAG/LLM error detail across the service boundary.
        logger.exception(
            "RAG pipeline failure",
            extra={"conversation_id": request.conversation_id, "user_id": request.user_id},
        )
        raise HTTPException(status_code=500, detail="AI service failed to generate an answer")

    return ChatResponseDTO(
        answer=result.answer,
        sources=[
            SourceDTO(
                doc_id=s.doc_id,
                source_type=s.source_type,
                title=s.title,
                relevance=s.relevance,
            )
            for s in result.sources
        ],
    )
