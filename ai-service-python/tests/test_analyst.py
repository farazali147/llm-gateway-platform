from __future__ import annotations

import asyncio
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.agents.analyst.schemas import (
    AnalystDraft,
    AnalystKeyPoint,
    AnalystStatus,
)
from app.agents.analyst.service import AnalystInputError, AnalystService
from app.agents.investigator.model import AgentModelError
from app.agents.investigator.schemas import (
    EvidenceItem,
    Finding,
    InvestigationStatus,
    InvestigatorReport,
)
from app.api.analyst import get_analyst
from app.config import settings
from app.main import app


def _report(
    status: InvestigationStatus = InvestigationStatus.COMPLETED,
    evidence: list[EvidenceItem] | None = None,
) -> InvestigatorReport:
    items = evidence or [
        EvidenceItem(
            evidence_id="doc-1::chunk-1",
            doc_id="doc-1",
            chunk_id="chunk-1",
            source_type="fixture",
            title="First source",
            snippet="The first fact is documented.",
        ),
        EvidenceItem(
            evidence_id="doc-2::chunk-1",
            doc_id="doc-2",
            chunk_id="chunk-1",
            source_type="fixture",
            title="Second source",
            snippet="The second fact conflicts with the first.",
        ),
    ]
    return InvestigatorReport(
        run_id="investigator-1",
        question="What is known?",
        status=status,
        summary="Two sources were found.",
        findings=[
            Finding(
                statement="The sources describe different facts.",
                evidence_ids=[item.evidence_id for item in items],
            )
        ],
        evidence=items,
        evidence_gaps=[],
        iterations_used=1,
        tool_calls_used=1,
        model_calls_used=2,
        trace=[],
        limitations=[],
    )


class _FakeModel:
    def __init__(self, draft: AnalystDraft | None = None):
        self.draft = draft or AnalystDraft(
            answer="The evidence supports the first fact, but the sources conflict.",
            key_points=[
                AnalystKeyPoint(
                    statement="The sources conflict.",
                    basis="directly_supported",
                    evidence_ids=["doc-1::chunk-1", "doc-2::chunk-1"],
                )
            ],
            evidence_gaps=["The conflict needs further investigation."],
        )
        self.calls = 0

    async def generate_json(self, prompt: str, schema: type[BaseModel]) -> BaseModel:
        self.calls += 1
        return self.draft


@pytest.mark.asyncio
async def test_valid_report_produces_grounded_synthesis():
    response = await AnalystService(_FakeModel()).analyze("What is known?", _report())

    assert response.status == AnalystStatus.COMPLETED
    assert response.investigator_run_id == "investigator-1"
    assert {citation.evidence_id for citation in response.citations} == {
        "doc-1::chunk-1",
        "doc-2::chunk-1",
    }
    assert response.model_calls_used == 1
    assert response.duration_ms >= 0


@pytest.mark.asyncio
async def test_failed_investigation_returns_insufficient_without_model_call():
    model = _FakeModel()
    response = await AnalystService(model).analyze(
        "What is known?",
        _report(InvestigationStatus.FAILED, []),
    )

    assert response.status == AnalystStatus.INSUFFICIENT_EVIDENCE
    assert response.model_calls_used == 0
    assert model.calls == 0


@pytest.mark.asyncio
async def test_unknown_citation_is_rejected_after_one_repair_attempt():
    model = _FakeModel(
        AnalystDraft(
            answer="Unsupported answer",
            key_points=[
                AnalystKeyPoint(
                    statement="Unknown claim",
                    basis="inference",
                    evidence_ids=["invented-id"],
                )
            ],
        )
    )
    response = await AnalystService(model).analyze("What is known?", _report())

    assert response.status == AnalystStatus.FAILED
    assert response.model_calls_used == 2
    assert response.citations == []


@pytest.mark.asyncio
async def test_oversized_input_is_rejected():
    oversized = _report(
        evidence=[
            EvidenceItem(
                evidence_id="doc::chunk",
                doc_id="doc",
                chunk_id="chunk",
                source_type="fixture",
                title="Source",
                snippet="x" * 25_000,
            )
        ]
    )

    with pytest.raises(AnalystInputError):
        await AnalystService(_FakeModel()).analyze("What is known?", oversized)


@pytest.mark.asyncio
async def test_model_timeout_returns_controlled_failure():
    class _SlowModel(_FakeModel):
        async def generate_json(self, prompt: str, schema: type[BaseModel]) -> BaseModel:
            await asyncio.sleep(0.05)
            return self.draft

    response = await AnalystService(_SlowModel(), timeout_seconds=0.001).analyze(
        "What is known?", _report()
    )
    assert response.status == AnalystStatus.FAILED
    assert response.model_calls_used == 2


def test_analyst_endpoint_requires_internal_key():
    settings.internal_service_key = "analyst-test-key"
    response = TestClient(app).post(
        "/internal/agents/analyst",
        json={"question": "What is known?", "investigatorReport": _report().model_dump()},
    )
    assert response.status_code == 401


def test_analyst_endpoint_uses_injected_service():
    settings.internal_service_key = "analyst-test-key"
    service = AnalystService(_FakeModel())
    app.dependency_overrides[get_analyst] = lambda: service
    try:
        response = TestClient(app).post(
            "/internal/agents/analyst",
            headers={"X-Internal-Service-Key": "analyst-test-key"},
            json={
                "question": "What is known?",
                "investigatorReport": _report().model_dump(mode="json"),
            },
        )
    finally:
        app.dependency_overrides.pop(get_analyst, None)

    assert response.status_code == 200
    assert response.json()["investigator_run_id"] == "investigator-1"
    assert response.json()["citations"][0]["doc_id"] == "doc-1"


class _FakeModelWithErrors:
    """Raises AgentModelError on specified call numbers, succeeds otherwise."""

    def __init__(self, raise_on: set[int], error: AgentModelError, fallback: AnalystDraft | None = None):
        self.raise_on = raise_on
        self.error = error
        self.fallback = fallback or AnalystDraft(
            answer="Recovered answer after error.",
            key_points=[
                AnalystKeyPoint(
                    statement="Recovered.",
                    basis="directly_supported",
                    evidence_ids=["doc-1::chunk-1"],
                )
            ],
        )
        self.calls = 0

    async def generate_json(self, prompt: str, schema: type[BaseModel]) -> BaseModel:
        self.calls += 1
        if self.calls in self.raise_on:
            raise self.error
        return self.fallback


@pytest.mark.asyncio
async def test_transient_quota_error_on_first_call_retried_and_completed():
    model = _FakeModelWithErrors(
        raise_on={1},
        error=AgentModelError("quota", category="QUOTA"),
    )
    response = await AnalystService(model).analyze("What is known?", _report())

    assert response.status == AnalystStatus.COMPLETED
    assert response.model_calls_used == 2
    assert model.calls == 2
    assert len(response.citations) >= 1


@pytest.mark.asyncio
async def test_quota_exhaustion_on_all_calls_returns_failed():
    model = _FakeModelWithErrors(
        raise_on={1, 2},
        error=AgentModelError("quota exhausted", category="QUOTA"),
    )
    response = await AnalystService(model).analyze("What is known?", _report())

    assert response.status == AnalystStatus.FAILED
    assert response.model_calls_used == 2
    assert any("QUOTA" in event.detail for event in response.trace)


@pytest.mark.asyncio
async def test_parse_error_on_all_calls_returns_failed():
    model = _FakeModelWithErrors(
        raise_on={1, 2},
        error=AgentModelError("parse failure", category="PARSE"),
    )
    response = await AnalystService(model).analyze("What is known?", _report())

    assert response.status == AnalystStatus.FAILED
    assert response.model_calls_used == 2
    assert any("PARSE" in event.detail for event in response.trace)
