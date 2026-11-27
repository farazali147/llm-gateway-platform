from __future__ import annotations

import asyncio
import time
import uuid

from app.agents.investigator.model import AgentModel, AgentModelError
from app.agents.investigator.schemas import (
    EvidenceItem,
    InvestigationStatus,
    InvestigatorReport,
    TraceEvent,
)
from app.agents.analyst.schemas import (
    AnalystCitation,
    AnalystDraft,
    AnalystKeyPoint,
    AnalystResponse,
    AnalystStatus,
)

MAX_EVIDENCE_ITEMS = 20
MAX_INPUT_TEXT = 24_000
MAX_OUTPUT_LENGTH = 6_000
MAX_MODEL_CALLS = 2
MODEL_TIMEOUT_SECONDS = 30


class AnalystInputError(ValueError):
    """Raised when the supplied Investigator report cannot be safely analyzed."""


class AnalystOutputError(RuntimeError):
    """Raised when the model cannot produce a grounded synthesis."""


def _trace(step: str, detail: str = "") -> TraceEvent:
    from datetime import datetime, timezone

    return TraceEvent(
        step=step,
        timestamp=datetime.now(timezone.utc),
        detail=detail,
    )


class AnalystService:
    def __init__(
        self,
        model: AgentModel,
        timeout_seconds: float = MODEL_TIMEOUT_SECONDS,
        max_input_text: int = MAX_INPUT_TEXT,
    ):
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.max_input_text = max_input_text

    def _validate_report(
        self,
        question: str,
        report: InvestigatorReport,
    ) -> dict[str, EvidenceItem]:
        normalized_question = question.strip()
        if not normalized_question or len(normalized_question) > 2_000:
            raise AnalystInputError("question must be between 1 and 2000 characters")
        if report.question != normalized_question:
            raise AnalystInputError("question does not match investigator report")
        if len(report.evidence) > MAX_EVIDENCE_ITEMS:
            raise AnalystInputError("investigator evidence exceeds the analysis limit")
        evidence = {item.evidence_id: item for item in report.evidence}
        if len(evidence) != len(report.evidence):
            raise AnalystInputError("investigator evidence contains duplicate identifiers")
        total_text = sum(len(item.snippet) + len(item.title) for item in evidence.values())
        if total_text > self.max_input_text:
            raise AnalystInputError("investigator evidence exceeds the input size limit")
        return evidence

    def _insufficient(
        self,
        report: InvestigatorReport,
        run_id: str,
        status: AnalystStatus = AnalystStatus.INSUFFICIENT_EVIDENCE,
        reason: str | None = None,
    ) -> AnalystResponse:
        gaps = list(report.evidence_gaps)
        if reason and reason not in gaps:
            gaps.append(reason)
        return AnalystResponse(
            run_id=run_id,
            investigator_run_id=report.run_id,
            question=report.question,
            status=status,
            answer="The available investigation evidence is insufficient to provide a grounded answer.",
            evidence_gaps=gaps[:10],
            limitations=["The Analyst does not perform additional retrieval or semantic verification."],
            model_calls_used=0,
            duration_ms=0,
            trace=[_trace("analysis_stopped", status.value)],
        )

    def _validate_draft(
        self,
        draft: AnalystDraft,
        evidence: dict[str, EvidenceItem],
    ) -> tuple[list[AnalystKeyPoint], list[AnalystCitation]]:
        if not draft.answer.strip() or len(draft.answer) > MAX_OUTPUT_LENGTH:
            raise AnalystOutputError("Analyst answer is empty or exceeds the output limit")
        referenced_ids: list[str] = []
        for point in draft.key_points:
            for evidence_id in point.evidence_ids:
                if evidence_id not in evidence:
                    raise AnalystOutputError("Analyst returned an unknown evidence identifier")
                referenced_ids.append(evidence_id)
        citations = [
            AnalystCitation(
                evidence_id=evidence_id,
                doc_id=evidence[evidence_id].doc_id,
                chunk_id=evidence[evidence_id].chunk_id,
                source_type=evidence[evidence_id].source_type,
                title=evidence[evidence_id].title,
            )
            for evidence_id in dict.fromkeys(referenced_ids)
        ]
        return draft.key_points, citations

    async def analyze(
        self,
        question: str,
        report: InvestigatorReport,
        run_id: str | None = None,
    ) -> AnalystResponse:
        started = time.perf_counter()
        analysis_run_id = run_id or str(uuid.uuid4())
        evidence = self._validate_report(question, report)
        if report.status in {
            InvestigationStatus.FAILED,
            InvestigationStatus.INSUFFICIENT_EVIDENCE,
        } or not evidence:
            return self._insufficient(report, analysis_run_id)

        evidence_text = "\n".join(
            f"- {item.evidence_id} | {item.source_type} | {item.title}: {item.snippet}"
            for item in evidence.values()
        )
        prompt = (
            "Return a JSON object with exactly these fields:\n"
            "  answer (string, 1-6000 chars): a grounded synthesis answer\n"
            "  key_points (array of objects, max 10): each object has:\n"
            "    statement (string): a key finding\n"
            "    basis (string): exactly 'directly_supported' or 'inference'\n"
            "    evidence_ids (array of strings): IDs from the evidence list below\n"
            "  evidence_gaps (array of strings, max 10): missing information\n"
            "Answer only from the supplied investigation evidence. Use only the supplied "
            "evidence IDs from the list below; do not invent identifiers. Label conclusions "
            "as 'inference' when they combine evidence. Preserve conflicts and identify "
            "missing information.\n"
            f"Question: {report.question}\n"
            f"Investigator status: {report.status.value}\n"
            f"Findings: {report.findings}\n"
            f"Evidence gaps: {report.evidence_gaps}\n"
            f"Evidence:\n{evidence_text}"
        )
        calls = 0
        trace = [_trace("analysis_started")]
        last_error: Exception | None = None
        for attempt in range(MAX_MODEL_CALLS):
            calls += 1
            trace.append(_trace("model_called", str(calls)))
            try:
                draft = await asyncio.wait_for(
                    self.model.generate_json(prompt, AnalystDraft),
                    timeout=self.timeout_seconds,
                )
                key_points, citations = self._validate_draft(draft, evidence)
                duration_ms = int((time.perf_counter() - started) * 1000)
                return AnalystResponse(
                    run_id=analysis_run_id,
                    investigator_run_id=report.run_id,
                    question=report.question,
                    status=AnalystStatus.COMPLETED,
                    answer=draft.answer,
                    key_points=key_points,
                    citations=citations,
                    evidence_gaps=draft.evidence_gaps or report.evidence_gaps,
                    limitations=[
                        "Semantic correctness is not independently verified.",
                        "The Analyst does not perform additional retrieval.",
                    ],
                    model_calls_used=calls,
                    duration_ms=duration_ms,
                    trace=trace + [_trace("analysis_completed")],
                )
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                last_error = exc
                if attempt == 0:
                    prompt += (
                        "\nReturn only the JSON object. The 'basis' field in each key_point "
                        "must be exactly 'directly_supported' or 'inference'. "
                        "Only use evidence_ids that appear in the evidence list above."
                    )

        duration_ms = int((time.perf_counter() - started) * 1000)
        category = getattr(last_error, "category", type(last_error).__name__ if last_error else "UNKNOWN")
        trace.append(_trace("analysis_failed", category))
        return AnalystResponse(
            run_id=analysis_run_id,
            investigator_run_id=report.run_id,
            question=report.question,
            status=AnalystStatus.FAILED,
            answer="The Analyst could not produce a grounded response.",
            evidence_gaps=["The synthesis model output was invalid or unavailable."],
            limitations=["No unvalidated model citations were returned."],
            model_calls_used=calls,
            duration_ms=duration_ms,
            trace=trace,
        )
