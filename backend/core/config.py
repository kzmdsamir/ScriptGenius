from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql://postgres:postgres@127.0.0.1:54322/postgres"

    # Ollama
    ollama_base_url: str = "http://localhost:11434"
    ollama_llm_model: str = "qwen3:8b"
    ollama_embed_model: str = "nomic-embed-text"
    ollama_temperature: float = 0.4
    ollama_num_ctx: int = 8192
    ollama_num_predict: int = 2048
    ollama_keep_alive: str = "10m"

    # Whisper / STT
    whisper_model: str = "base"
    whisper_device: str = "auto"
    whisper_temp_dir: str = "./tmp/audio"

    # Ingestion
    ingest_timeout_seconds: int = 300
    ingest_max_retries: int = 3
    transcript_langs: str = "en,en-US,en-GB"
    enable_stt_fallback: bool = True

    # Similarity pipeline
    similarity_candidate_count: int = 50
    similarity_context_count: int = 5
    similarity_alpha: float = 0.6
    similarity_beta: float = 0.4
    top_script_boost: float = 1.5
    top_script_min_count: int = 3

    # API
    api_key: str = "scriptgenius-local-dev-key"
    api_version: str = "v1"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
