import json
from functools import lru_cache

from app.config import settings
from app.rag.embeddings.embedder import Embedder
from app.rag.embeddings.vector_store import FaissVectorStore
from app.rag.generation.gemini_client import GeminiLLMClient
from app.rag.models import Chunk
from app.rag.pipeline import RAGPipeline
from app.rag.retrieval.bm25_index import Bm25Index
from app.rag.retrieval.dense_retriever import DenseRetriever
from app.rag.retrieval.reranker import CrossEncoderReranker


@lru_cache(maxsize=1)
def get_pipeline() -> RAGPipeline:
    """Loads all indices/models once per process; lru_cache means every request
    reuses this instance instead of re-loading embedding/reranker models each time."""
    chunks = [Chunk(**c) for c in json.loads((settings.index_dir / "chunks.json").read_text())]
    chunks_by_id = {c.chunk_id: c for c in chunks}

    bm25_index = Bm25Index.load(settings.index_dir / "bm25")
    embedder = Embedder()
    vector_store = FaissVectorStore.load(settings.index_dir / "faiss")
    dense_retriever = DenseRetriever(embedder, vector_store)
    reranker = CrossEncoderReranker()
    llm_client = GeminiLLMClient()

    return RAGPipeline(bm25_index, dense_retriever, reranker, llm_client, chunks_by_id)
