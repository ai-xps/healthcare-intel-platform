from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="HIP_", env_file=".env", extra="ignore")

    data_dir: Path = ROOT / "data" / "synthetic"
    models_lock_path: Path = ROOT / "models.lock.json"
    embedder: str = "hash"  # hash | bge
    rerank: bool = False
    llm_base_url: str | None = None
    llm_api_key: str | None = None
    llm_model: str = "gpt-4o-mini"
    log_content: bool = False
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "hip_passages"
    price_per_million_prompt_tokens: float | None = None
    price_per_million_completion_tokens: float | None = None
    abstain_min_score: float = 0.01
    abstain_min_overlap: float = 0.05
    chunk_target_words: int = 160
    chunk_overlap_words: int = 40
    rrf_k: int = 60
    candidate_depth: int = 20
    default_top_k: int = 5
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    enable_graph: bool = True
    enable_bayesian: bool = True
    neo4j_uri: str | None = None
    neo4j_user: str = "neo4j"
    neo4j_password: str | None = None
    otlp_endpoint: str | None = None
    api_key: str | None = None
    # Governed claim workflow. Traces are local teaching files, not durable cloud storage.
    # govern_max_retries is extra attempts after the first. The workflow caps the
    # total at three so a bad setting cannot turn a timeout into an open-ended wait.
    trace_dir: Path = ROOT / "var" / "traces"
    govern_timeout_seconds: float = 5.0
    govern_max_retries: int = 1



@lru_cache
def get_settings() -> Settings:
    return Settings()
