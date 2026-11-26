import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.chat import router as chat_router
from app.api.evals import router as evals_router
from app.api.health import router as health_router
from app.api.investigator import router as investigator_router
from app.api.analyst import router as analyst_router
from app.config import settings
from app.dependencies import get_pipeline

logger = logging.getLogger(__name__)

app = FastAPI(title="Enterprise AI Platform - RAG Service")
app.include_router(chat_router)
app.include_router(evals_router)
app.include_router(health_router)
app.include_router(investigator_router)
app.include_router(analyst_router)


@app.on_event("startup")
def warm_up() -> None:
    if not settings.internal_service_key:
        raise RuntimeError("RAG_INTERNAL_SERVICE_KEY must be set")
    logger.info("Warming up RAG pipeline (loading indexes and models)...")
    get_pipeline()
    logger.info("RAG pipeline ready")


@app.exception_handler(RequestValidationError)
def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(status_code=400, content={"detail": "Invalid request"})


@app.exception_handler(Exception)
def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error on %s", request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal AI service error"})
