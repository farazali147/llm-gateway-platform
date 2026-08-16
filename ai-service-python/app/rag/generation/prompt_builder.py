from app.rag.models import ScoredChunk

_SYSTEM_INSTRUCTIONS = (
    "You are an enterprise knowledge assistant. Answer strictly using the evidence "
    "below. Cite evidence using [1], [2], etc. matching the numbering shown. "
    "If the evidence does not contain the answer, say so explicitly."
)


def build_rag_prompt(question: str, evidence: list[ScoredChunk]) -> str:
    evidence_block = "\n\n".join(
        f"[{i + 1}] Source: {sc.chunk.source_type} | Title: {sc.chunk.title}\n{sc.chunk.content}"
        for i, sc in enumerate(evidence)
    )
    return (
        f"{_SYSTEM_INSTRUCTIONS}\n\n"
        f"EVIDENCE:\n{evidence_block}\n\n"
        f"QUESTION: {question}\n\nANSWER:"
    )
