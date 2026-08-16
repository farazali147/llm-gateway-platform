import json
from pathlib import Path

import faiss
import numpy as np


class FaissVectorStore:
    """Flat inner-product index over normalized embeddings (= cosine similarity).
    Exact and fast enough for a ~10-15k chunk corpus; an ANN index (HNSW/IVF) only
    earns its complexity at much larger scale than this Phase 1 corpus."""

    def __init__(self, dim: int):
        self.index = faiss.IndexFlatIP(dim)
        self.chunk_ids: list[str] = []

    def add(self, embeddings: np.ndarray, chunk_ids: list[str]) -> None:
        self.index.add(embeddings.astype("float32"))
        self.chunk_ids.extend(chunk_ids)

    def search(self, query_vec: np.ndarray, k: int) -> list[tuple[str, float]]:
        scores, indices = self.index.search(query_vec.astype("float32").reshape(1, -1), k)
        return [
            (self.chunk_ids[i], float(s))
            for s, i in zip(scores[0], indices[0])
            if i != -1
        ]

    def save(self, directory: Path) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.index, str(directory / "index.faiss"))
        (directory / "chunk_ids.json").write_text(json.dumps(self.chunk_ids))

    @classmethod
    def load(cls, directory: Path) -> "FaissVectorStore":
        store = cls.__new__(cls)
        store.index = faiss.read_index(str(directory / "index.faiss"))
        store.chunk_ids = json.loads((directory / "chunk_ids.json").read_text())
        return store
