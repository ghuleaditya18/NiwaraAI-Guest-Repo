"""Abstract embedding provider interface and validation utilities."""

from abc import ABC, abstractmethod
from collections.abc import Sequence
import math


class EmbeddingConfigurationError(RuntimeError):
    """Raised when embedding provider settings or credentials are missing or invalid."""


class EmbeddingValidationError(ValueError):
    """Raised when embedding inputs or returned vectors fail validation."""


class EmbeddingProviderError(RuntimeError):
    """Raised when an external embedding API request fails."""


class PgvectorUnavailableError(RuntimeError):
    """Raised when PostgreSQL pgvector extension or vector column is not installed."""


def validate_embedding_vector(
    vector: Sequence[float], expected_dimensions: int
) -> list[float]:
    """Validate vector length and ensure every component is a finite float."""
    if vector is None:
        raise EmbeddingValidationError("Embedding vector must not be None.")
    if len(vector) != expected_dimensions:
        raise EmbeddingValidationError(
            f"Expected {expected_dimensions} embedding dimensions, got {len(vector)}."
        )

    validated: list[float] = []
    for idx, value in enumerate(vector):
        try:
            numeric = float(value)
        except (TypeError, ValueError) as exc:
            raise EmbeddingValidationError(
                f"Embedding value at index {idx} is not numeric."
            ) from exc
        if not math.isfinite(numeric):
            raise EmbeddingValidationError(
                f"Embedding value at index {idx} is not finite."
            )
        validated.append(numeric)

    return validated


def format_document_for_embedding(title: str | None, content: str) -> str:
    """Format a knowledge chunk using Gemini asymmetric document retrieval syntax."""
    cleaned_content = (content or "").strip()
    if not cleaned_content:
        raise EmbeddingValidationError("Document content must not be empty.")
    cleaned_title = (title or "").strip()
    if cleaned_title:
        return f"title: {cleaned_title} | text: {cleaned_content}"
    return f"text: {cleaned_content}"


def format_query_for_embedding(query: str) -> str:
    """Format a user search query using Gemini asymmetric query retrieval syntax."""
    cleaned_query = (query or "").strip()
    if not cleaned_query:
        raise EmbeddingValidationError("Search query must not be empty.")
    return f"task: search result | query: {cleaned_query}"


class EmbeddingProvider(ABC):
    """Provider interface enabling interchangeable embedding backends."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Identifier for the embedding provider (e.g. 'openai')."""

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Configured embedding model name."""

    @property
    @abstractmethod
    def dimensions(self) -> int:
        """Expected embedding vector dimensionality."""

    @abstractmethod
    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Generate validated embedding vectors for a non-empty batch of texts."""

    def embed_text(self, text: str) -> list[float]:
        """Generate a single embedding vector for one input string."""
        vectors = self.embed_texts([text])
        if len(vectors) != 1:
            raise EmbeddingValidationError(
                f"Expected 1 vector for single input, received {len(vectors)}."
            )
        return vectors[0]
