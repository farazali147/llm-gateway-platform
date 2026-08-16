from app.config import settings
from app.rag.generation.llm_client import LLMClient
from app.rag.generation.prompt_builder import build_rag_prompt
from app.rag.models import Chunk, Citation, RAGResponse
from app.rag.retrieval.bm25_index import Bm25Index
from app.rag.retrieval.dense_retriever import DenseRetriever
from app.rag.retrieval.hybrid import reciprocal_rank_fusion
from app.rag.retrieval.reranker import CrossEncoderReranker


class RAGPipeline:
    def __init__(
        self,
        bm25_index: Bm25Index,
        dense_retriever: DenseRetriever,
        reranker: CrossEncoderReranker,
        llm_client: LLMClient,
        chunks_by_id: dict[str, Chunk],
    ):
        self.bm25_index = bm25_index
        self.dense_retriever = dense_retriever
        self.reranker = reranker
        self.llm_client = llm_client
        self.chunks_by_id = chunks_by_id

    def retrieve(self, question: str) -> list[Chunk]:
     bm25_candidates = self.bm25_index.search(
        question,
        settings.bm25_top_k,
    )

     dense_candidates = self.dense_retriever.search(
        question,
        settings.dense_top_k,
    )

     fused = reciprocal_rank_fusion(
        [bm25_candidates, dense_candidates],
        k=settings.rrf_k,
    )

     candidates = [
        self.chunks_by_id[chunk_id]
        for chunk_id, _score in fused
        if chunk_id in self.chunks_by_id
    ]

     return candidates[:settings.rerank_candidate_k]

    

    def answer(self, question: str) -> RAGResponse:
        candidates = self.retrieve(question)
        top_evidence = self.reranker.rerank(question, candidates, settings.rerank_top_n)
        prompt = build_rag_prompt(question, top_evidence)
        answer_text = self.llm_client.generate(prompt)
        sources = [
            Citation(
                doc_id=sc.chunk.doc_id,
                source_type=sc.chunk.source_type,
                title=sc.chunk.title,
                relevance=sc.score,
            )
            for sc in top_evidence
        ]
        return RAGResponse(answer=answer_text, sources=sources)
