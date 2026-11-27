from __future__ import annotations

import asyncio
import json
import re
from typing import Protocol

from pydantic import BaseModel, ValidationError

from app.rag.generation.gemini_client import GeminiLLMClient


class AgentModel(Protocol):
    async def generate_json(self, prompt: str, schema: type[BaseModel]) -> BaseModel:
        ...


class AgentModelError(RuntimeError):
    """Raised when the agent model cannot produce a valid bounded response."""

    def __init__(self, message: str, category: str = "UNKNOWN") -> None:
        super().__init__(message)
        self.category = category


_STEP_NAMES = {
    "SearchPlan": "investigator search planning",
    "EvidenceAssessment": "investigator evidence assessment",
    "AnalystDraft": "analyst synthesis",
}
_FENCED_JSON_RE = re.compile(
    r"\A\s*```(?:json)?[ \t]*(?:\r?\n)?(.*?)(?:\r?\n)?```[ \t]*\Z",
    re.IGNORECASE | re.DOTALL,
)
_MAX_429_RETRIES = 2


def _categorize_error(exc: Exception) -> str:
    name = type(exc).__name__
    if "ResourceExhausted" in name:
        return "QUOTA"
    if "DeadlineExceeded" in name or "Timeout" in name:
        return "TIMEOUT"
    return "API"


def _get_retry_delay(exc: Exception) -> float | None:
    """Return retry delay in seconds if the provider supplied one, else None."""
    for attr in ("retry_delay", "_retry_delay"):
        val = getattr(exc, attr, None)
        if isinstance(val, (int, float)) and val > 0:
            return float(val)
    text = str(exc)
    m = re.search(r"retry_delay\s*\{[^}]*seconds:\s*(\d+)", text)
    if m:
        return float(m.group(1))
    m = re.search(r"[Rr]etry[-_][Aa]fter[:\s]+(\d+\.?\d*)", text)
    if m:
        return float(m.group(1))
    return None


def _extract_json_object(response: str) -> dict[str, object]:
    if not isinstance(response, str):
        raise TypeError("model response must be text")

    text = response.strip()
    fenced_match = _FENCED_JSON_RE.fullmatch(text)
    if fenced_match:
        text = fenced_match.group(1).strip()

    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        payload = None
    if isinstance(payload, dict):
        return payload

    decoder = json.JSONDecoder()
    for start, character in enumerate(text):
        if character != "{":
            continue
        try:
            payload, _ = decoder.raw_decode(text[start:])
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict):
            return payload

    raise ValueError("model response did not contain a JSON object")


class GeminiAgentModel:
    def __init__(self, client: GeminiLLMClient | None = None):
        self.client = client or GeminiLLMClient()

    async def generate_json(self, prompt: str, schema: type[BaseModel]) -> BaseModel:
        step = _STEP_NAMES.get(schema.__name__, f"agent {schema.__name__}")
        response: str | None = None
        for attempt in range(1 + _MAX_429_RETRIES):
            try:
                response = await asyncio.to_thread(self.client.generate, prompt)
                break
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                category = _categorize_error(exc)
                if category == "QUOTA" and attempt < _MAX_429_RETRIES:
                    delay = _get_retry_delay(exc)
                    if delay is not None:
                        # Let outer wait_for cancel us if delay exceeds budget
                        await asyncio.sleep(delay)
                        continue
                raise AgentModelError(
                    f"{step}: model generation failed ({category})",
                    category=category,
                ) from None

        try:
            assert response is not None
            payload = _extract_json_object(response)
            return schema.model_validate(payload)
        except (ValidationError, TypeError, ValueError) as exc:
            raise AgentModelError(
                f"{step}: invalid JSON output ({type(exc).__name__})",
                category="PARSE",
            ) from None
