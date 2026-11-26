from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class InvestigationStatus(StrEnum):
    COMPLETED = "COMPLETED"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    BUDGET_EXHAUSTED = "BUDGET_EXHAUSTED"
    FAILED = "FAILED"


class EvidenceItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence_id: str
    doc_id: str
    chunk_id: str
    source_type: str
    title: str
    snippet: str


class Finding(BaseModel):
    model_config = ConfigDict(extra="forbid")

    statement: str
    evidence_ids: list[str] = Field(default_factory=list)
    basis: str = "directly_supported"


class TraceEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    step: str
    timestamp: datetime
    detail: str = ""


class InvestigatorReport(BaseModel):
    model_config = ConfigDict(extra="forbid", protected_namespaces=())

    run_id: str
    question: str
    status: InvestigationStatus
    summary: str
    findings: list[Finding] = Field(default_factory=list)
    evidence: list[EvidenceItem] = Field(default_factory=list)
    evidence_gaps: list[str] = Field(default_factory=list)
    iterations_used: int
    tool_calls_used: int
    model_calls_used: int
    trace: list[TraceEvent] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class InvestigatorRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    question: str = Field(min_length=1, max_length=2_000)
    correlation_id: str | None = Field(default=None, max_length=256, alias="correlationId")


class SearchPlan(BaseModel):
    queries: list[str] = Field(min_length=1, max_length=3)


class EvidenceAssessment(BaseModel):
    sufficient: bool
    summary: str = ""
    gaps: list[str] = Field(default_factory=list, max_length=5)
