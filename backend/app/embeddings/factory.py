"""Factory for selecting the configured embedding provider."""

from app.core.config import Settings, get_settings
from app.embeddings.base import EmbeddingConfigurationError, EmbeddingProvider
from app.embeddings.gemini_provider import GeminiEmbeddingProvider
from app.embeddings.openai_provider import OpenAIEmbeddingProvider


def create_embedding_provider(settings: Settings | None = None) -> EmbeddingProvider:
    """Instantiate the configured embedding provider without requiring unused provider keys."""
    resolved = settings if settings is not None else get_settings()
    provider_name = resolved.embedding_provider.strip().lower()

    if provider_name == "gemini":
        return GeminiEmbeddingProvider(
            api_key=resolved.gemini_api_key,
            model=resolved.embedding_model,
            dimensions=resolved.embedding_dimensions,
            timeout_seconds=resolved.embedding_timeout_seconds,
        )

    if provider_name == "openai":
        return OpenAIEmbeddingProvider(
            api_key=resolved.openai_api_key,
            model=resolved.embedding_model,
            dimensions=resolved.embedding_dimensions,
            timeout_seconds=resolved.embedding_timeout_seconds,
        )

    raise EmbeddingConfigurationError(
        f"Unsupported EMBEDDING_PROVIDER: '{resolved.embedding_provider}'. "
        "Supported providers: 'gemini', 'openai'."
    )
