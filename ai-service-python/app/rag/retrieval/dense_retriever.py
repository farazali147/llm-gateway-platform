from app.rag.embeddings.embedder import Embedder
from app.rag.embeddings.vector_store import FaissVectorStore


class DenseRetriever:
    def __init__(self, embedder: Embedder, store: FaissVectorStore):
        self.embedder = embedder
        self.store = store

    def search(self, query: str, k: int) -> list[tuple[str, float]]:
        query_vec = self.embedder.encode([query])[0]
        return self.store.search(query_vec, k)
