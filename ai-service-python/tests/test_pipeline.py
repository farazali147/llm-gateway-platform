from app.rag.generation.llm_client import LLMClient
from app.rag.models import Chunk, ScoredChunk
from app.rag.pipeline import RAGPipeline


class _StubBm25:
    def search(self, query, k):
        return [("c1", 5.0)]


class _StubDense:
    def search(self, query, k):
        return [("c2", 0.9)]


class _StubReranker:
    def rerank(self, query, chunks, top_n):
        return [ScoredChunk(chunk=chunks[0], score=1.0, rank=0)]


class _StubLLM(LLMClient):
    def generate(self, prompt: str) -> str:
        assert "QUESTION:" in prompt
        return "stubbed answer"


def _make_chunk(chunk_id: str, doc_id: str) -> Chunk:
    return Chunk(
        chunk_id=chunk_id, doc_id=doc_id, source_type="github", title="T",
        content="content", chunk_index=0, total_chunks=1, selection_type="ground_truth",
    )


def test_retrieve_fuses_bm25_and_dense_hits():
    chunks_by_id = {"c1": _make_chunk("c1", "d1"), "c2": _make_chunk("c2", "d2")}
    pipeline = RAGPipeline(_StubBm25(), _StubDense(), _StubReranker(), _StubLLM(), chunks_by_id)

    retrieved = pipeline.retrieve("some question")

    assert {c.chunk_id for c in retrieved} == {"c1", "c2"}


def test_answer_returns_llm_output_with_citations():
    chunks_by_id = {"c1": _make_chunk("c1", "d1"), "c2": _make_chunk("c2", "d2")}
    pipeline = RAGPipeline(_StubBm25(), _StubDense(), _StubReranker(), _StubLLM(), chunks_by_id)

    response = pipeline.answer("some question")

    assert response.answer == "stubbed answer"
    assert response.sources[0].doc_id == "d1"