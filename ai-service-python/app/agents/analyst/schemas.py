from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from app.agents.investigator.schemas import EvidenceItem, InvestigatorReport, TraceEvent


class AnalystStatus(StrEnum):
    COMPLETED = "COMPLETED"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    FAILED = "FAILED"
    BUDGET_EXHAUSTED = "BUDGET_EXHAUSTED"


class AnalystKeyPoint(BaseModel):
    model_config = ConfigDict(extra="forbid")

    statement: str = Field(min_length=1, max_length=1_000)
    basis: str = Field(pattern="^(directly_supported|inference)$")
    evidence_ids: list[str] = Field(default_factory=list, max_length=20)


class AnalystCitation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence_id: str
    doc_id: str
    chunk_id: str
    source_type: str
    title: str


class AnalystDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answer: str = Field(min_length=1, max_length=6_000)
    key_points: list[AnalystKeyPoint] = Field(default_factory=list, max_length=10)
    evidence_gaps: list[str] = Field(default_factory=list, max_length=10)


class AnalystRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    question: str = Field(min_length=1, max_length=2_000)
    investigator_report: InvestigatorReport = Field(alias="investigatorReport")
    correlation_id: str | None = Field(default=None, max_length=256, alias="correlationId")


class AnalystResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", protected_namespaces=())

    run_id: str
    investigator_run_id: str
    question: str
    status: AnalystStatus
    answer: str
    key_points: list[AnalystKeyPoint] = Field(default_factory=list)
    citations: list[AnalystCitation] = Field(default_factory=list)
    evidence_gaps: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    model_calls_used: int
    duration_ms: int
    trace: list[TraceEvent] = Field(default_factory=list)
