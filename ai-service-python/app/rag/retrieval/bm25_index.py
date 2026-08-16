import json
from pathlib import Path

import bm25s

from app.rag.models import Chunk


class Bm25Index:
    """Exact-match lexical search — carries the load for enterprise identifiers
    (ticket numbers, error codes, version strings) that embeddings tend to blur."""

    def __init__(self):
        self.retriever: bm25s.BM25 | None = None
        self.chunk_ids: list[str] = []

    def build(self, chunks: list[Chunk]) -> None:
        self.chunk_ids = [c.chunk_id for c in chunks]
        corpus_tokens = bm25s.tokenize(
    [
        f"{c.title}\n{c.content}"
        for c in chunks
    ],
    stopwords="en"
)
        self.retriever = bm25s.BM25()
        self.retriever.index(corpus_tokens)

    def search(self, query: str, k: int) -> list[tuple[str, float]]:
        query_tokens = bm25s.tokenize(query, stopwords="en")
        results, scores = self.retriever.retrieve(query_tokens, k=k, corpus=self.chunk_ids)
        return list(zip(results[0].tolist(), scores[0].tolist()))

    def save(self, directory: Path) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        self.retriever.save(str(directory / "bm25"))
        (directory / "chunk_ids.json").write_text(json.dumps(self.chunk_ids))

    @classmethod
    def load(cls, directory: Path) -> "Bm25Index":
        store = cls()
        store.retriever = bm25s.BM25.load(str(directory / "bm25"), load_corpus=False)
        store.chunk_ids = json.loads((directory / "chunk_ids.json").read_text())
        return store
