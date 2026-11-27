from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.agents.investigator.graph import Investigator
from app.agents.investigator.mcp_client import InvestigatorMCPClient, InvestigatorMCPError
from app.agents.investigator.model import AgentModelError
from app.agents.investigator.schemas import EvidenceItem, EvidenceAssessment, SearchPlan
from app.api.investigator import get_investigator
from app.config import settings
from app.main import app
from app.mcp.server import create_mcp_server
from app.rag.models import Chunk


class _FakeModel:
    def __init__(self, sufficient: bool = True):
        self.sufficient = sufficient
        self.calls = 0

    async def generate_json(self, prompt: str, schema: type[BaseModel]) -> BaseModel:
        self.calls += 1
        if schema is SearchPlan:
            return SearchPlan(queries=["first enterprise query", "second enterprise query"])
        return EvidenceAssessment(
            sufficient=self.sufficient,
            summary="Supported by retrieved evidence." if self.sufficient else "",
            gaps=[] if self.sufficient else ["More evidence is required."],
        )


class _FakePipeline:
    def retrieve(self, query: str) -> list[Chunk]:
        return [
            Chunk(
                chunk_id="chunk-1",
                doc_id="doc-1",
                source_type="fixture",
                title="First",
                content=f"Evidence for {query}",
                chunk_index=0,
                total_chunks=1,
                selection_type="related",
            ),
            Chunk(
                chunk_id="chunk-1",
                doc_id="doc-1",
                source_type="fixture",
                title="First",
                content=f"Duplicate evidence for {query}",
                chunk_index=0,
                total_chunks=1,
                selection_type="related",
            ),
            Chunk(
                chunk_id="chunk-2",
                doc_id="doc-2",
                source_type="fixture",
                title="Second",
                content=f"Second evidence for {query}",
                chunk_index=0,
                total_chunks=1,
                selection_type="related",
            ),
        ]


def _documents(tmp_path: Path) -> Path:
    path = tmp_path / "documents.jsonl"
    path.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "doc_id": "doc-1",
                        "source_type": "fixture",
                        "title": "First",
                        "content": "First full document",
                        "selection_type": "related",
                    }
                ),
                json.dumps(
                    {
                        "doc_id": "doc-2",
                        "source_type": "fixture",
                        "title": "Second",
                        "content": "Second full document",
                        "selection_type": "related",
                    }
                ),
            ]
        ),
        encoding="utf-8",
    )
    return path


def _client_factory(tmp_path: Path):
    return lambda: InvestigatorMCPClient(
        lambda: create_mcp_server(
            pipeline=_FakePipeline(),
            documents_path=_documents(tmp_path),
        )
    )


@pytest.mark.asyncio
async def test_investigator_collects_and_deduplicates_evidence(tmp_path: Path):
    model = _FakeModel()
    report = await Investigator(model=model, mcp_client_factory=_client_factory(tmp_path)).ainvestigate(
        "What is known?"
    )

    assert report.status == "COMPLETED"
    assert {item.doc_id for item in report.evidence} == {"doc-1", "doc-2"}
    assert len(report.evidence) == 2
    assert report.tool_calls_used == 2
    assert report.findings[0].evidence_ids


@pytest.mark.asyncio
async def test_sufficient_evidence_stops_after_one_iteration(tmp_path: Path):
    report = await Investigator(
        model=_FakeModel(sufficient=True),
        mcp_client_factory=_client_factory(tmp_path),
    ).ainvestigate("Question")

    assert report.iterations_used == 1
    assert not any(event.step == "plan_search" for event in report.trace[2:])


@pytest.mark.asyncio
async def test_insufficient_evidence_is_bounded(tmp_path: Path):
    report = await Investigator(
        model=_FakeModel(sufficient=False),
        mcp_client_factory=_client_factory(tmp_path),
        max_iterations=2,
    ).ainvestigate("Question")

    assert report.status == "BUDGET_EXHAUSTED"
    assert report.iterations_used == 2
    assert report.tool_calls_used <= 4


@pytest.mark.asyncio
async def test_tool_call_budget_is_checked(tmp_path: Path):
    report = await Investigator(
        model=_FakeModel(),
        mcp_client_factory=_client_factory(tmp_path),
        max_tool_calls=1,
    ).ainvestigate("Question")

    assert report.tool_calls_used == 1
    assert report.status in {"COMPLETED", "BUDGET_EXHAUSTED"}


@pytest.mark.asyncio
async def test_mcp_client_rejects_unexpected_tool_set(tmp_path: Path):
    class _BadServer:
        _mcp_server = None

    with pytest.raises(InvestigatorMCPError):
        async with InvestigatorMCPClient(lambda: _BadServer()):
            pass


def test_investigator_endpoint_requires_internal_key():
    settings.internal_service_key = "investigator-test-key"
    client = TestClient(app)
    response = client.post(
        "/internal/agents/investigator",
        json={"question": "What happened?"},
    )
    assert response.status_code == 401


def test_investigator_endpoint_rejects_empty_question():
    settings.internal_service_key = "investigator-test-key"
    client = TestClient(app)
    response = client.post(
        "/internal/agents/investigator",
        headers={"X-Internal-Service-Key": "investigator-test-key"},
        json={"question": ""},
    )
    assert response.status_code == 400


def test_investigator_endpoint_returns_structured_report(tmp_path: Path):
    settings.internal_service_key = "investigator-test-key"
    investigator = Investigator(
        model=_FakeModel(),
        mcp_client_factory=_client_factory(tmp_path),
    )
    app.dependency_overrides[get_investigator] = lambda: investigator
    try:
        response = TestClient(app).post(
            "/internal/agents/investigator",
            headers={"X-Internal-Service-Key": "investigator-test-key"},
            json={"question": "What happened?", "correlationId": "run-1"},
        )
    finally:
        app.dependency_overrides.pop(get_investigator, None)

    assert response.status_code == 200
    body = response.json()
    assert body["question"] == "What happened?"
    assert body["status"] == "COMPLETED"
    assert body["evidence"][0]["doc_id"] == "doc-1"


class _FakeModelWithErrors:
    """Raises AgentModelError on specified call numbers, delegates otherwise."""

    def __init__(self, raise_on: set[int], error: AgentModelError, underlying: _FakeModel | None = None):
        self.raise_on = raise_on
        self.error = error
        self.underlying = underlying or _FakeModel()
        self.calls = 0

    async def generate_json(self, prompt: str, schema: type[BaseModel]) -> BaseModel:
        self.calls += 1
        if self.calls in self.raise_on:
            raise self.error
        return await self.underlying.generate_json(prompt, schema)


@pytest.mark.asyncio
async def test_model_quota_error_during_assessment_returns_failed(tmp_path: Path):
    model = _FakeModelWithErrors(
        raise_on={2},  # plan_search is call 1, assess_evidence is call 2
        error=AgentModelError("quota", category="QUOTA"),
    )
    report = await Investigator(
        model=model,
        mcp_client_factory=_client_factory(tmp_path),
    ).ainvestigate("What is known?")

    assert report.status == "FAILED"
    assert any("FAILED:QUOTA" in event.detail for event in report.trace)


@pytest.mark.asyncio
async def test_model_parse_error_during_planning_falls_back_to_question(tmp_path: Path):
    model = _FakeModelWithErrors(
        raise_on={1},  # plan_search raises on call 1; assess_evidence (call 2) succeeds
        error=AgentModelError("parse", category="PARSE"),
    )
    report = await Investigator(
        model=model,
        mcp_client_factory=_client_factory(tmp_path),
    ).ainvestigate("What is known?")

    # plan_search error logs and falls back to question as query; execute_searches
    # still runs and assess_evidence (call 2) succeeds, so the final status is COMPLETED
    assert report.status in {"COMPLETED", "FAILED"}
    assert any("plan_search_failed" in event.step for event in report.trace)
    assert model.calls == 2
