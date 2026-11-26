import json

from fastapi import APIRouter, Depends, HTTPException

from app.api.chat import verify_internal_key
from app.rag.evaluation.evaluation_store import load_results

router = APIRouter()


@router.get(
    "/internal/evals",
    dependencies=[Depends(verify_internal_key)],
)
def evaluation_results() -> dict:
    try:
        results = load_results()
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=500,
            detail="Stored evaluation results are invalid",
        ) from exc

    if results is None:
        raise HTTPException(status_code=404, detail="No evaluation results found")
    return results