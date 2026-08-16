from sentence_transformers import CrossEncoder

from app.config import settings
from app.rag.models import Chunk, ScoredChunk


class CrossEncoderReranker:
    def __init__(self, model_name: str | None = None):
        self.model = CrossEncoder(model_name or settings.reranker_model_name)

    def rerank(self, query: str, chunks: list[Chunk], top_n: int) -> list[ScoredChunk]:
        if not chunks:
            return []
        pairs = [(query, c.content) for c in chunks]
        scores = self.model.predict(pairs)
        scored = [ScoredChunk(chunk=c, score=float(s)) for c, s in zip(chunks, scores)]
        scored.sort(key=lambda sc: sc.score, reverse=True)
        for rank, sc in enumerate(scored[:top_n]):
            sc.rank = rank
        return scored[:top_n]
