from pathlib import Path

from pydantic_settings import BaseSettings


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    data_dir: Path = PROJECT_ROOT / "data" / "enterprise_corpus"
    index_dir: Path = PROJECT_ROOT / "data" / "index"
    benchmark_path: Path = PROJECT_ROOT / "data" / "benchmark" / "questions.jsonl"

    embedding_model_name: str = "BAAI/bge-small-en-v1.5"
    reranker_model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"

    chunk_target_chars: int = 1000
    chunk_overlap_chars: int = 150
    chunk_max_chars: int = 1800

    bm25_top_k: int = 30
    dense_top_k: int = 30
    rrf_k: int = 60
    rerank_candidate_k: int = 40
    rerank_top_n: int = 8

    gemini_api_key: str = ""
    gemini_model_name: str = "gemini-3.6-flash"

    class Config:
        env_file = ".env"
        env_prefix = "RAG_"


settings = Settings()