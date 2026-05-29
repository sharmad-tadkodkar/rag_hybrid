from pydantic_settings import BaseSettings
from pathlib import Path
from typing import Literal


class Settings(BaseSettings):
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    llm_provider: Literal["anthropic", "openai"] = "anthropic"
    chroma_persist_dir: str = "./chroma_data"
    upload_dir: str = "./uploads"
    embedding_model: str = "all-MiniLM-L6-v2"
    claude_model: str = "claude-sonnet-4-20250514"
    openai_model: str = "gpt-4o"
    chunk_size: int = 512
    chunk_overlap: int = 64
    top_k_results: int = 6
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    # Ingestion runtime
    ingest_backend: Literal["local", "cloud"] = "local"
    cloud_ingest_url: str = ""
    max_upload_mb: int = 200
    max_pages: int = 1000             # absolute cap, any mode
    max_pages_local_docling: int = 250  # tighter cap for local CPU Docling
    subprocess_memory_limit_mb: int = 5120
    ingest_timeout_sec: int = 900

    class Config:
        env_file = ".env"


settings = Settings()

Path(settings.chroma_persist_dir).mkdir(parents=True, exist_ok=True)
Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
