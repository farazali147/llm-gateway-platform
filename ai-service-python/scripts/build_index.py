import json
from dataclasses import asdict

from app.config import settings
from app.rag.embeddings.embedder import Embedder
from app.rag.embeddings.vector_store import FaissVectorStore
from app.rag.ingestion.chunker import chunk_document
from app.rag.ingestion.loader import load_documents
from app.rag.ingestion.normalizer import normalize_text
from app.rag.models import Chunk, Document
from app.rag.retrieval.bm25_index import Bm25Index


def build() -> None:
    docs_path = settings.data_dir / "documents.jsonl"
    print(f"Loading documents from {docs_path}")

    all_chunks: list[Chunk] = []
    for document in load_documents(docs_path):
        normalized = Document(**{**asdict(document), "content": normalize_text(document.content)})
        all_chunks.extend(chunk_document(normalized))

    print(f"Produced {len(all_chunks)} chunks from corpus")

    settings.index_dir.mkdir(parents=True, exist_ok=True)
    (settings.index_dir / "chunks.json").write_text(json.dumps([asdict(c) for c in all_chunks]))

    print("Building dense embeddings + FAISS index")
    embedder = Embedder()
    embedding_texts = [
    f"Title: {c.title}\n\n{c.content}"
    for c in all_chunks
    ]
    embeddings = embedder.encode(embedding_texts)
    vector_store = FaissVectorStore(dim=embeddings.shape[1])
    vector_store.add(embeddings, [c.chunk_id for c in all_chunks])
    vector_store.save(settings.index_dir / "faiss")

    print("Building BM25 index")
    bm25_index = Bm25Index()
    bm25_index.build(all_chunks)
    bm25_index.save(settings.index_dir / "bm25")

    print(f"Index artifacts written to {settings.index_dir}")


if __name__ == "__main__":
    build()
