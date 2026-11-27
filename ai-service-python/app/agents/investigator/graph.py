from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timezone
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from app.agents.investigator.mcp_client import InvestigatorMCPClient
from app.agents.investigator.model import AgentModel, GeminiAgentModel
from app.agents.investigator.schemas import (
    EvidenceItem,
    Finding,
    InvestigationStatus,
    InvestigatorReport,
    EvidenceAssessment,
    SearchPlan,
    TraceEvent,
)
from app.mcp.server import create_mcp_server

MAX_ITERATIONS = 2
MAX_TOOL_CALLS = 8
MAX_RESULTS_PER_SEARCH = 8
MAX_EVIDENCE = 20
GRAPH_RECURSION_LIMIT = 12
EXECUTION_TIMEOUT_SECONDS = 60


class InvestigatorState(TypedDict):
    question: str
    run_id: str
    iteration: int
    tool_calls: int
    model_calls: int
    queries: list[str]
    evidence: dict[str, EvidenceItem]
    gaps: list[str]
    summary: str
    status: str
    findings: list[Finding]
    trace: list[TraceEvent]
    error: str | None


def _event(step: str, detail: str = "") -> TraceEvent:
    return TraceEvent(step=step, timestamp=datetime.now(timezone.utc), detail=detail)


def _evidence_from_result(item: dict) -> EvidenceItem | None:
    required = ("chunkId", "docId", "sourceType", "title", "snippet")
    if any(not isinstance(item.get(key), str) for key in required):
        return None
    chunk_id = item["chunkId"]
    return EvidenceItem(
        evidence_id=f"{item['docId']}::{chunk_id}",
        doc_id=item["docId"],
        chunk_id=chunk_id,
        source_type=item["sourceType"],
        title=item["title"],
        snippet=item["snippet"],
    )


class Investigator:
    def __init__(
        self,
        model: AgentModel | None = None,
        mcp_client_factory=None,
        max_iterations: int = MAX_ITERATIONS,
        max_tool_calls: int = MAX_TOOL_CALLS,
        max_results_per_search: int = MAX_RESULTS_PER_SEARCH,
        timeout_seconds: float = EXECUTION_TIMEOUT_SECONDS,
    ):
        self.model = model or GeminiAgentModel()
        self.mcp_client_factory = mcp_client_factory or (
            lambda: InvestigatorMCPClient(create_mcp_server)
        )
        self.max_iterations = max_iterations
        self.max_tool_calls = max_tool_calls
        self.max_results_per_search = max_results_per_search
        self.timeout_seconds = timeout_seconds
        self.graph = self._build_graph()

    def _build_graph(self):
        graph = StateGraph(InvestigatorState)
        graph.add_node("plan_search", self._plan_search)
        graph.add_node("execute_searches", self._execute_searches)
        graph.add_node("assess_evidence", self._assess_evidence)
        graph.add_node("build_report", self._build_report)
        graph.add_edge(START, "plan_search")
        graph.add_edge("plan_search", "execute_searches")
        graph.add_edge("execute_searches", "assess_evidence")
        graph.add_conditional_edges(
            "assess_evidence",
            self._route_after_assessment,
            {"continue": "plan_search", "finish": "build_report"},
        )
        graph.add_edge("build_report", END)
        return graph.compile()

    async def _plan_search(self, state: InvestigatorState) -> dict:
        trace = state["trace"] + [_event("plan_search")]
        prompt = (
            "Return JSON with a queries array containing up to three concise search "
            "queries for this enterprise question. Do not answer the question.\n"
            f"Question: {state['question']}"
        )
        try:
            plan = await self.model.generate_json(prompt, SearchPlan)
            return {
                "queries": [q.strip() for q in plan.queries if q.strip()][:3],
                "model_calls": state["model_calls"] + 1,
                "trace": trace,
            }
        except Exception as exc:
            category = getattr(exc, "category", type(exc).__name__)
            error = "Unable to create a safe search plan"
            return {
                "queries": [state["question"]],
                "error": f"{category}: {error}",
                "status": InvestigationStatus.FAILED.value,
                "trace": trace + [_event("plan_search_failed", f"{category}: {error}")],
            }

    async def _execute_searches(self, state: InvestigatorState) -> dict:
        trace = state["trace"] + [_event("execute_searches")]
        if state["tool_calls"] >= self.max_tool_calls:
            return {
                "status": InvestigationStatus.BUDGET_EXHAUSTED.value,
                "trace": trace,
            }
        evidence = dict(state["evidence"])
        tool_calls = state["tool_calls"]
        status = state["status"]
        async with self.mcp_client_factory() as client:
            for query in state["queries"]:
                if tool_calls >= self.max_tool_calls:
                    status = InvestigationStatus.BUDGET_EXHAUSTED.value
                    break
                result = await client.search(query, self.max_results_per_search)
                tool_calls += 1
                for raw in result["results"]:
                    item = _evidence_from_result(raw)
                    if item and len(evidence) < MAX_EVIDENCE:
                        evidence[item.evidence_id] = item
        return {
            "evidence": evidence,
            "tool_calls": tool_calls,
            "status": status,
            "trace": trace + [_event("evidence_collected", str(len(evidence)))],
        }

    async def _assess_evidence(self, state: InvestigatorState) -> dict:
        if not state["evidence"]:
            return {
                "status": InvestigationStatus.INSUFFICIENT_EVIDENCE.value,
                "gaps": ["No relevant evidence was returned by the knowledge tools."],
                "iteration": state["iteration"] + 1,
                "trace": state["trace"] + [_event("evidence_assessed", "INSUFFICIENT_EVIDENCE")],
            }
        evidence_text = "\n".join(
            f"- {item.evidence_id}: {item.snippet}" for item in state["evidence"].values()
        )
        prompt = (
            "Return JSON with sufficient (boolean), summary (string), and gaps (array). "
            "Assess only whether the evidence addresses the question.\n"
            f"Question: {state['question']}\nEvidence:\n{evidence_text}"
        )
        try:
            assessment = await self.model.generate_json(prompt, EvidenceAssessment)
            status = (
                InvestigationStatus.COMPLETED.value
                if assessment.sufficient
                else InvestigationStatus.INSUFFICIENT_EVIDENCE.value
            )
            next_iteration = state["iteration"] + 1
            if next_iteration >= self.max_iterations and not assessment.sufficient:
                status = InvestigationStatus.BUDGET_EXHAUSTED.value
            return {
                "model_calls": state["model_calls"] + 1,
                "summary": assessment.summary,
                "gaps": assessment.gaps,
                "status": status,
                "iteration": next_iteration,
                "trace": state["trace"] + [_event("evidence_assessed", status)],
            }
        except Exception as exc:
            category = getattr(exc, "category", type(exc).__name__)
            return {
                "status": InvestigationStatus.FAILED.value,
                "gaps": ["Evidence sufficiency could not be assessed safely."],
                "iteration": state["iteration"] + 1,
                "trace": state["trace"] + [_event("evidence_assessed", f"FAILED:{category}")],
            }

    def _route_after_assessment(self, state: InvestigatorState) -> str:
        if state["status"] == InvestigationStatus.COMPLETED.value:
            return "finish"
        if state["status"] == InvestigationStatus.FAILED.value:
            return "finish"
        if state["iteration"] >= self.max_iterations:
            state["status"] = InvestigationStatus.BUDGET_EXHAUSTED.value
            return "finish"
        return "continue"

    async def _build_report(self, state: InvestigatorState) -> dict:
        state["trace"].append(_event("build_report"))
        if not state["summary"]:
            state["summary"] = "The available evidence was insufficient to answer the question."
        return {}

    async def ainvestigate(self, question: str, run_id: str | None = None) -> InvestigatorReport:
        normalized = question.strip()
        if not normalized or len(normalized) > 2_000:
            raise ValueError("question must be between 1 and 2000 characters")
        initial: InvestigatorState = {
            "question": normalized,
            "run_id": run_id or str(uuid.uuid4()),
            "iteration": 0,
            "tool_calls": 0,
            "model_calls": 0,
            "queries": [],
            "evidence": {},
            "gaps": [],
            "summary": "",
            "status": InvestigationStatus.INSUFFICIENT_EVIDENCE.value,
            "findings": [],
            "trace": [_event("investigation_started")],
            "error": None,
        }
        try:
            final = await asyncio.wait_for(
                self.graph.ainvoke(
                    initial,
                    config={"recursion_limit": GRAPH_RECURSION_LIMIT},
                ),
                timeout=self.timeout_seconds,
            )
        except asyncio.CancelledError:
            raise
        except asyncio.TimeoutError:
            final = initial
            final["status"] = InvestigationStatus.BUDGET_EXHAUSTED.value
            final["gaps"] = ["Investigation timed out before completion."]
            final["trace"].append(_event("investigation_timeout"))
        except Exception:
            final = initial
            final["status"] = InvestigationStatus.FAILED.value
            final["gaps"] = ["Investigation failed before a safe report could be produced."]
            final["trace"].append(_event("investigation_failed"))
        if final["status"] == InvestigationStatus.COMPLETED.value and final["evidence"]:
            final["findings"] = [
                Finding(
                    statement=final["summary"],
                    evidence_ids=list(final["evidence"])[:MAX_EVIDENCE],
                )
            ]
        final["trace"].append(_event("investigation_completed", final["status"]))
        return InvestigatorReport(
            run_id=final["run_id"],
            question=final["question"],
            status=final["status"],
            summary=final["summary"],
            findings=final["findings"],
            evidence=list(final["evidence"].values())[:MAX_EVIDENCE],
            evidence_gaps=final["gaps"],
            iterations_used=final["iteration"],
            tool_calls_used=final["tool_calls"],
            model_calls_used=final["model_calls"],
            trace=final["trace"][-40:],
            limitations=["No document-level authorization or tenant isolation is implemented."],
        )


def create_investigator(**kwargs) -> Investigator:
    return Investigator(**kwargs)
