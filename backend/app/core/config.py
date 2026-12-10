"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = BACKEND_DIR / ".env"


class Settings(BaseSettings):
    """Environment-backed configuration settings."""

    app_name: str = Field(default="NiwaraAI Guest Backend", alias="APP_NAME")
    app_env: str = Field(default="development", alias="APP_ENV")
    database_url: str = Field(default="", alias="DATABASE_URL")
    cors_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        alias="CORS_ORIGINS",
    )
    chunk_size: int = Field(default=700, alias="CHUNK_SIZE", ge=50, le=10000)
    chunk_overlap: int = Field(default=100, alias="CHUNK_OVERLAP", ge=0, le=5000)
    embedding_provider: str = Field(default="gemini", alias="EMBEDDING_PROVIDER")
    embedding_model: str = Field(
        default="gemini-embedding-2", alias="EMBEDDING_MODEL"
    )
    embedding_dimensions: int = Field(
        default=1536, alias="EMBEDDING_DIMENSIONS", ge=1, le=4096
    )
    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    embedding_timeout_seconds: float = Field(
        default=30.0, alias="EMBEDDING_TIMEOUT_SECONDS", gt=0
    )
    embedding_batch_size: int = Field(
        default=32, alias="EMBEDDING_BATCH_SIZE", ge=1, le=2048
    )
    retrieval_top_k: int = Field(default=3, alias="RETRIEVAL_TOP_K", ge=1, le=10)
    retrieval_min_similarity: float = Field(
        default=0.72, alias="RETRIEVAL_MIN_SIMILARITY", ge=0.0, le=1.0
    )
    gemini_generation_model: str = Field(
        default="gemini-3.8-flash", alias="GEMINI_GENERATION_MODEL"
    )
    gemini_generation_temperature: float = Field(
        default=0.2, alias="GEMINI_GENERATION_TEMPERATURE", ge=0.0, le=2.0
    )
    gemini_generation_max_output_tokens: int = Field(
        default=512, alias="GEMINI_GENERATION_MAX_OUTPUT_TOKENS", ge=32, le=8192
    )
    llm_timeout_seconds: float = Field(
        default=30.0, alias="LLM_TIMEOUT_SECONDS", gt=0
    )
    llm_max_context_chars: int = Field(
        default=4000, alias="LLM_MAX_CONTEXT_CHARS", ge=200, le=50000
    )

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    @model_validator(mode="after")
    def validate_chunk_settings(self) -> "Settings":
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("CHUNK_OVERLAP must be strictly less than CHUNK_SIZE.")
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
