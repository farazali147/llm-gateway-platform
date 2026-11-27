import numpy as np
from sentence_transformers import SentenceTransformer

from app.config import settings


class Embedder:
    def __init__(self, model_name: str | None = None, model_kwargs: dict | None = None):
        self.model = SentenceTransformer(
            model_name or settings.embedding_model_name,
            **({"model_kwargs": model_kwargs} if model_kwargs else {}),
        )

    def encode(self, texts: list[str], batch_size: int = 32) -> np.ndarray:
        return self.model.encode(
            texts,
            batch_size=batch_size,
            normalize_embeddings=True,
            show_progress_bar=len(texts) > 100,
            convert_to_numpy=True,
        )
