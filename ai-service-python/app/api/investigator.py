import logging

from fastapi import APIRouter, Depends, HTTPException

from app.agents.investigator.graph import Investigator, create_investigator
from app.agents.investigator.schemas import InvestigatorRequest, InvestigatorReport
from app.api.chat import verify_internal_key

logger = logging.getLogger(__name__)
router = APIRouter()


def get_investigator() -> Investigator:
    return create_investigator()


@router.post(
    "/internal/agents/investigator",
    response_model=InvestigatorReport,
    dependencies=[Depends(verify_internal_key)],
)
async def investigate(
    request: InvestigatorRequest,
    investigator: Investigator = Depends(get_investigator),
) -> InvestigatorReport:
    try:
        return await investigator.ainvestigate(
            request.question,
            request.correlation_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except TimeoutError as exc:
        raise HTTPException(status_code=504, detail="Investigator timed out") from exc
    except Exception:
        logger.exception("Investigator execution failed")
        raise HTTPException(status_code=503, detail="Investigator unavailable")
