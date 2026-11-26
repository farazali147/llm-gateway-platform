import json
from statistics import mean

from app.config import settings
from app.rag.embeddings.embedder import Embedder
from app.rag.embeddings.vector_store import FaissVectorStore
from app.rag.evaluation.benchmark_loader import load_benchmark
from app.rag.evaluation.metrics import mean_reciprocal_rank, recall_at_k
from app.rag.models import Chunk
from app.rag.retrieval.bm25_index import Bm25Index
from app.rag.retrieval.dense_retriever import DenseRetriever
from app.rag.retrieval.hybrid import reciprocal_rank_fusion


def _unique_doc_ids(chunk_ids: list[str], chunks_by_id: dict[str, Chunk]) -> list[str]:
    """Retrieval is at chunk granularity but the benchmark's ground truth is at
    document granularity, so we collapse chunk hits to their parent doc, first-seen order."""
    seen, ordered = set(), []
    for cid in chunk_ids:
        doc_id = chunks_by_id[cid].doc_id
        if doc_id not in seen:
            seen.add(doc_id)
            ordered.append(doc_id)
    return ordered


def run_evaluation() -> dict[str, float]:
    chunks = [Chunk(**c) for c in json.loads((settings.index_dir / "chunks.json").read_text())]
    chunks_by_id = {c.chunk_id: c for c in chunks}

    bm25_index = Bm25Index.load(settings.index_dir / "bm25")
    embedder = Embedder()
    vector_store = FaissVectorStore.load(settings.index_dir / "faiss")
    dense_retriever = DenseRetriever(embedder, vector_store)

    questions = load_benchmark(settings.benchmark_path)
    recalls_5, recalls_10, recalls_20, mrrs = [], [], [], []

    for q in questions:
        bm25_hits = bm25_index.search(q.question, settings.bm25_top_k)
        dense_hits = dense_retriever.search(q.question, settings.dense_top_k)
        fused = reciprocal_rank_fusion([bm25_hits, dense_hits], k=settings.rrf_k)
        doc_ids = _unique_doc_ids([cid for cid, _ in fused], chunks_by_id)

        recalls_5.append(recall_at_k(doc_ids, q.expected_doc_ids, 5))
        recalls_10.append(recall_at_k(doc_ids, q.expected_doc_ids, 10))
        recalls_20.append(recall_at_k(doc_ids, q.expected_doc_ids, 20))
        mrrs.append(mean_reciprocal_rank(doc_ids, q.expected_doc_ids))

    print(f"Questions evaluated: {len(questions)}")
    metrics = {
        "recall_at_5": mean(recalls_5),
        "recall_at_10": mean(recalls_10),
        "recall_at_20": mean(recalls_20),
        "mrr": mean(mrrs),
    }

    print(f"Recall@5:  {metrics['recall_at_5']:.3f}")
    print(f"Recall@10: {metrics['recall_at_10']:.3f}")
    print(f"Recall@20: {metrics['recall_at_20']:.3f}")
    print(f"MRR:       {metrics['mrr']:.3f}")
    return metrics


if __name__ == "__main__":
    run_evaluation()
