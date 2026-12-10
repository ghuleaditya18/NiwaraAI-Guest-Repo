"""OpenAI Embeddings API provider implementation."""

from typing import Any
from openai import (
    APIConnectionError,
    APIError,
    APITimeoutError,
    AuthenticationError,
    OpenAI,
    RateLimitError,
)

from app.embeddings.base import (
    EmbeddingConfigurationError,
    EmbeddingProvider,
    EmbeddingProviderError,
    EmbeddingValidationError,
    validate_embedding_vector,
)


class OpenAIEmbeddingProvider(EmbeddingProvider):
    """Generates embeddings using the OpenAI Embeddings API."""

    def __init__(
        self,
        *,
        api_key: str,
        model: str = "text-embedding-3-small",
        dimensions: int = 1536,
        timeout_seconds: float = 30.0,
        client: Any | None = None,
    ) -> None:
        if not api_key or not api_key.strip():
            raise EmbeddingConfigurationError(
                "OPENAI_API_KEY is not configured. Set it in backend/.env before generating embeddings."
            )
        if not model or not model.strip():
            raise EmbeddingConfigurationError("EMBEDDING_MODEL must not be empty.")
        if dimensions <= 0:
            raise EmbeddingConfigurationError(
                "EMBEDDING_DIMENSIONS must be a positive integer."
            )

        self._model_name = model.strip()
        self._dimensions = dimensions
        self._client = (
            client
            if client is not None
            else OpenAI(api_key=api_key.strip(), timeout=timeout_seconds, max_retries=2)
        )

    @property
    def provider_name(self) -> str:
        return "openai"

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def dimensions(self) -> int:
        return self._dimensions

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            raise EmbeddingValidationError("Input text batch must not be empty.")

        cleaned_texts: list[str] = []
        for idx, text in enumerate(texts):
            if not isinstance(text, str) or not text.strip():
                raise EmbeddingValidationError(
                    f"Input text at index {idx} must be a non-empty string."
                )
            cleaned_texts.append(text.strip())

        try:
            response = self._client.embeddings.create(
                model=self._model_name,
                input=cleaned_texts,
                dimensions=self._dimensions,
            )
        except APITimeoutError as exc:
            raise EmbeddingProviderError(
                "OpenAI embedding request timed out. Please retry."
            ) from exc
        except RateLimitError as exc:
            err_code = getattr(exc, "code", None)
            err_type = getattr(exc, "type", None)
            if err_code in {"insufficient_quota", "credit_balance_exhausted"} or err_type == "insufficient_quota":
                raise EmbeddingProviderError(
                    "OpenAI API quota or credit balance is exhausted. Check OpenAI billing and credits."
                ) from exc
            raise EmbeddingProviderError(
                "OpenAI embedding rate limit exceeded. Please wait and retry."
            ) from exc
        except AuthenticationError as exc:
            raise EmbeddingProviderError(
                "OpenAI authentication failed. Check OPENAI_API_KEY in backend/.env."
            ) from exc
        except APIConnectionError as exc:
            raise EmbeddingProviderError(
                "Unable to connect to the OpenAI Embeddings API."
            ) from exc
        except APIError as exc:
            raise EmbeddingProviderError(
                f"OpenAI Embeddings API error (status {getattr(exc, 'status_code', 'unknown')})."
            ) from exc
        except Exception as exc:  # noqa: BLE001
            raise EmbeddingProviderError(
                "Unexpected error while calling OpenAI Embeddings API."
            ) from exc

        data = getattr(response, "data", None)
        if not data:
            raise EmbeddingValidationError(
                "OpenAI embedding response did not contain any embedding vectors."
            )

        ordered_items = sorted(
            data, key=lambda item: getattr(item, "index", 0)
        )
        if len(ordered_items) != len(cleaned_texts):
            raise EmbeddingValidationError(
                f"Expected {len(cleaned_texts)} embeddings from API, received {len(ordered_items)}."
            )

        return [
            validate_embedding_vector(
                getattr(item, "embedding", None), self._dimensions
            )
            for item in ordered_items
        ]
