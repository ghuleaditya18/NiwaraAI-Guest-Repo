"""Google Gemini Embeddings API provider implementation."""

from typing import Any
from google import genai
from google.genai import errors as genai_errors
from google.genai import types
import httpx
import requests

from app.embeddings.base import (
    EmbeddingConfigurationError,
    EmbeddingProvider,
    EmbeddingProviderError,
    EmbeddingValidationError,
    validate_embedding_vector,
)


class GeminiEmbeddingProvider(EmbeddingProvider):
    """Generates embeddings using the Google Gen AI SDK (gemini-embedding-2)."""

    def __init__(
        self,
        *,
        api_key: str,
        model: str = "gemini-embedding-2",
        dimensions: int = 1536,
        timeout_seconds: float = 30.0,
        client: Any | None = None,
    ) -> None:
        if not api_key or not api_key.strip():
            raise EmbeddingConfigurationError(
                "GEMINI_API_KEY is not configured. Set it in backend/.env before generating Gemini embeddings."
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
            else genai.Client(
                api_key=api_key.strip(),
                http_options=types.HttpOptions(timeout=max(1000, int(timeout_seconds * 1000))),
            )
        )

    @property
    def provider_name(self) -> str:
        return "gemini"

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def dimensions(self) -> int:
        return self._dimensions

    def _map_api_error(self, exc: genai_errors.APIError) -> EmbeddingProviderError:
        code = getattr(exc, "code", None)
        status = str(getattr(exc, "status", "") or "").upper()
        message = str(getattr(exc, "message", "") or "").lower()

        if code in (401, 403) or status in {"UNAUTHENTICATED", "PERMISSION_DENIED"} or "api key" in message:
            return EmbeddingProviderError(
                "Gemini API authentication failed. Verify GEMINI_API_KEY in backend/.env."
            )
        if code == 429 or status == "RESOURCE_EXHAUSTED":
            if "quota" in message or "billing" in message or "limit: 0" in message:
                return EmbeddingProviderError(
                    "Gemini API quota exhausted. Check your Gemini API quota or billing limits."
                )
            return EmbeddingProviderError(
                "Gemini API rate limit exceeded. Please wait and retry."
            )
        if code in (408, 504) or status == "DEADLINE_EXCEEDED" or "timeout" in message:
            return EmbeddingProviderError(
                "Gemini embedding request timed out. Please retry."
            )
        if code == 404 or status == "NOT_FOUND":
            return EmbeddingProviderError(
                f"Gemini embedding model '{self._model_name}' was not found or is unavailable for this API key."
            )
        return EmbeddingProviderError(
            f"Gemini Embeddings API error (status {code or 'unknown'})."
        )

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

        vectors: list[list[float]] = []
        for text in cleaned_texts:
            try:
                response = self._client.models.embed_content(
                    model=self._model_name,
                    contents=text,
                    config=types.EmbedContentConfig(
                        output_dimensionality=self._dimensions
                    ),
                )
            except genai_errors.APIError as exc:
                raise self._map_api_error(exc) from exc
            except (TimeoutError, httpx.TimeoutException, requests.Timeout) as exc:
                raise EmbeddingProviderError(
                    "Gemini embedding request timed out. Please retry."
                ) from exc
            except Exception as exc:  # noqa: BLE001
                raise EmbeddingProviderError(
                    "Unexpected error while calling Gemini Embeddings API."
                ) from exc

            embeddings = getattr(response, "embeddings", None)
            if not embeddings:
                raise EmbeddingValidationError(
                    "Gemini embedding response did not contain any embedding vectors."
                )
            if len(embeddings) != 1:
                raise EmbeddingValidationError(
                    f"Expected 1 embedding per chunk request, received {len(embeddings)}."
                )

            values = getattr(embeddings[0], "values", None)
            vectors.append(validate_embedding_vector(values, self._dimensions))

        return vectors
