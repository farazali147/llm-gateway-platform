import logging

from fastapi import APIRouter, Depends, HTTPException

from app.agents.analyst.schemas import AnalystRequest, AnalystResponse
from app.agents.analyst.service import AnalystService
from app.agents.investigator.model import GeminiAgentModel
from app.api.chat import verify_internal_key

logger = logging.getLogger(__name__)
router = APIRouter()


def get_analyst() -> AnalystService:
    return AnalystService(GeminiAgentModel())


@router.post(
    "/internal/agents/analyst",
    response_model=AnalystResponse,
    dependencies=[Depends(verify_internal_key)],
)
async def analyze(
    request: AnalystRequest,
    analyst: AnalystService = Depends(get_analyst),
) -> AnalystResponse:
    try:
        return await analyst.analyze(
            request.question,
            request.investigator_report,
            request.correlation_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except TimeoutError as exc:
        raise HTTPException(status_code=504, detail="Analyst timed out") from exc
    except Exception:
        logger.exception("Analyst execution failed")
        raise HTTPException(status_code=503, detail="Analyst unavailable")
