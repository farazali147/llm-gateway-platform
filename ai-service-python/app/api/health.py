from fastapi import APIRouter

from app.config import settings
from app.dependencies import get_pipeline

router = APIRouter()


@router.get("/internal/health")
def health() -> dict:
    # cache_info() reads lru_cache's internal counters — it never calls get_pipeline(),
    # so checking readiness here can't accidentally trigger a multi-second model load.
    rag_loaded = get_pipeline.cache_info().currsize > 0
    llm_configured = bool(settings.gemini_api_key)
    return {
        "status": "ok",
        "ragLoaded": rag_loaded,
        "llmConfigured": llm_configured,
    }
