from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    data_dir: Path = Path("data/enterprise_corpus")
    index_dir: Path = Path("data/index")
    benchmark_path: Path = Path("data/benchmark/questions.jsonl")

    embedding_model_name: str = "BAAI/bge-small-en-v1.5"
    reranker_model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"

    # Chunking is paragraph-aware, not blind fixed-size slicing (see ingestion/chunker.py).
    chunk_target_chars: int = 1000
    chunk_overlap_chars: int = 150
    chunk_max_chars: int = 1800

    bm25_top_k: int = 30
    dense_top_k: int = 30
    rrf_k: int = 60
    rerank_top_n: int = 8
    rerank_candidate_k: int = 40

    gemini_api_key: str = ""
    gemini_model_name: str = "gemini-3.5-flash-lite"

    internal_service_key: str = ""

    class Config:
        env_file = ".env"
        env_prefix = "RAG_"


settings = Settings()
