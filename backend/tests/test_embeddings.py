"""Unit tests for Gemini & OpenAI embedding providers, formatting, batching, and pgvector guards."""

from types import SimpleNamespace
from google.genai import errors as genai_errors
import httpx
from openai import APITimeoutError, AuthenticationError, RateLimitError
import pytest
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.embeddings.base import (
    EmbeddingConfigurationError,
    EmbeddingProvider,
    EmbeddingProviderError,
    EmbeddingValidationError,
    PgvectorUnavailableError,
    format_document_for_embedding,
    format_query_for_embedding,
    validate_embedding_vector,
)
from app.embeddings.embedding_service import (
    check_pgvector_status,
    chunk_needs_embedding,
    compute_chunk_content_hash,
    ensure_pgvector_ready,
    generate_embeddings_for_chunks,
)
from app.embeddings.factory import create_embedding_provider
from app.embeddings.gemini_provider import GeminiEmbeddingProvider
from app.embeddings.openai_provider import OpenAIEmbeddingProvider
from app.models.knowledge_chunk import KnowledgeChunk
from app.services.document_processing_service import process_knowledge_documents


class _MockFakeEmbeddingProvider(EmbeddingProvider):
    """Deterministic test double recording calls (never used as real API proof)."""

    def __init__(self, dimensions: int = 1536, model: str = "gemini-embedding-2") -> None:
        self._dimensions = dimensions
        self._model = model
        self.calls: list[list[str]] = []

    @property
    def provider_name(self) -> str:
        return "mock"

    @property
    def model_name(self) -> str:
        return self._model

    @property
    def dimensions(self) -> int:
        return self._dimensions

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        self.calls.append(list(texts))
        return [[0.01] * self._dimensions for _ in texts]


def test_gemini_default_configuration_and_provider_selection() -> None:
    """Default configuration selects Gemini without requiring OPENAI_API_KEY."""
    gemini_settings = Settings(
        _env_file=None,
        GEMINI_API_KEY="fake-gemini-key-for-unit-test",
        OPENAI_API_KEY="",
        EMBEDDING_PROVIDER="gemini",
        EMBEDDING_MODEL="gemini-embedding-2",
        EMBEDDING_DIMENSIONS=1536,
    )
    provider = create_embedding_provider(gemini_settings)
    assert isinstance(provider, GeminiEmbeddingProvider)
    assert provider.provider_name == "gemini"
    assert provider.model_name == "gemini-embedding-2"
    assert provider.dimensions == 1536

    # Missing GEMINI_API_KEY raises EmbeddingConfigurationError
    missing_gemini = Settings(
        _env_file=None,
        GEMINI_API_KEY="",
        EMBEDDING_PROVIDER="gemini",
    )
    with pytest.raises(EmbeddingConfigurationError):
        create_embedding_provider(missing_gemini)

    # OpenAI selection remains supported independently
    openai_settings = Settings(
        _env_file=None,
        OPENAI_API_KEY="sk-test-key",
        GEMINI_API_KEY="",
        EMBEDDING_PROVIDER="openai",
        EMBEDDING_MODEL="text-embedding-3-small",
        EMBEDDING_DIMENSIONS=1536,
    )
    openai_provider = create_embedding_provider(openai_settings)
    assert isinstance(openai_provider, OpenAIEmbeddingProvider)

    unsupported = Settings(_env_file=None, EMBEDDING_PROVIDER="unknown")
    with pytest.raises(EmbeddingConfigurationError):
        create_embedding_provider(unsupported)


def test_asymmetric_retrieval_formatting() -> None:
    """Document and query formatters follow Gemini asymmetric retrieval syntax."""
    doc_text = format_document_for_embedding(
        "Breakfast Timings", "Breakfast is served from 7:00 AM to 10:00 AM."
    )
    assert doc_text == "title: Breakfast Timings | text: Breakfast is served from 7:00 AM to 10:00 AM."

    query_text = format_query_for_embedding("What time is breakfast?")
    assert query_text == "task: search result | query: What time is breakfast?"

    with pytest.raises(EmbeddingValidationError):
        format_document_for_embedding("Title", "   ")
    with pytest.raises(EmbeddingValidationError):
        format_query_for_embedding("")


def test_gemini_provider_valid_response_and_per_chunk_calls() -> None:
    """Mocked Gemini SDK returns validated 1536-dim vectors one chunk per call."""
    recorded_calls: list[dict] = []

    class _FakeModels:
        @staticmethod
        def embed_content(*, model: str, contents: str, config):
            recorded_calls.append(
                {
                    "model": model,
                    "contents": contents,
                    "output_dimensionality": config.output_dimensionality,
                }
            )
            return SimpleNamespace(embeddings=[SimpleNamespace(values=[0.25] * 1536)])

    provider = GeminiEmbeddingProvider(
        api_key="fake-gemini-key",
        model="gemini-embedding-2",
        dimensions=1536,
        client=SimpleNamespace(models=_FakeModels()),
    )
    vectors = provider.embed_texts(
        [
            "title: Breakfast Timings | text: Breakfast is served from 7:00 AM to 10:00 AM.",
            "title: Check-in Information | text: Standard check-in time begins at 2:00 PM.",
        ]
    )
    assert len(vectors) == 2
    assert len(vectors[0]) == 1536
    assert len(vectors[1]) == 1536
    assert len(recorded_calls) == 2
    assert recorded_calls[0]["model"] == "gemini-embedding-2"
    assert recorded_calls[0]["output_dimensionality"] == 1536


def test_gemini_provider_invalid_response_and_dimension_validation() -> None:
    """Missing embeddings, extra embeddings, or wrong dimensions raise EmbeddingValidationError."""

    class _EmptyResponseModels:
        @staticmethod
        def embed_content(**_kwargs):
            return SimpleNamespace(embeddings=[])

    provider_empty = GeminiEmbeddingProvider(
        api_key="fake-gemini-key",
        client=SimpleNamespace(models=_EmptyResponseModels()),
    )
    with pytest.raises(EmbeddingValidationError):
        provider_empty.embed_text("title: Test | text: Hello")

    class _WrongDimModels:
        @staticmethod
        def embed_content(**_kwargs):
            return SimpleNamespace(embeddings=[SimpleNamespace(values=[0.1] * 768)])

    provider_wrong_dim = GeminiEmbeddingProvider(
        api_key="fake-gemini-key",
        dimensions=1536,
        client=SimpleNamespace(models=_WrongDimModels()),
    )
    with pytest.raises(EmbeddingValidationError):
        provider_wrong_dim.embed_text("title: Test | text: Hello")


def test_gemini_provider_auth_quota_and_timeout_errors_never_leak_key() -> None:
    """Gemini API auth, quota, and timeout errors map safely without exposing GEMINI_API_KEY."""
    secret_key = "AIza-super-secret-test-key-999"

    class _AuthFailModels:
        @staticmethod
        def embed_content(**_kwargs):
            raise genai_errors.APIError(
                401,
                {"error": {"message": "API key not valid", "status": "UNAUTHENTICATED"}},
            )

    class _QuotaFailModels:
        @staticmethod
        def embed_content(**_kwargs):
            raise genai_errors.APIError(
                429,
                {
                    "error": {
                        "message": "You exceeded your current quota, please check billing.",
                        "status": "RESOURCE_EXHAUSTED",
                    }
                },
            )

    class _TimeoutFailModels:
        @staticmethod
        def embed_content(**_kwargs):
            raise httpx.ReadTimeout("timed out")

    for fake_models, expected_substr in (
        (_AuthFailModels(), "authentication failed"),
        (_QuotaFailModels(), "quota exhausted"),
        (_TimeoutFailModels(), "timed out"),
    ):
        provider = GeminiEmbeddingProvider(
            api_key=secret_key,
            client=SimpleNamespace(models=fake_models),
        )
        with pytest.raises(EmbeddingProviderError) as exc_info:
            provider.embed_text("title: Test | text: Wi-Fi")
        msg = str(exc_info.value)
        assert expected_substr in msg.lower()
        assert secret_key not in msg


def test_openai_provider_valid_response_and_error_handling() -> None:
    """Existing OpenAI provider remains functional and handles errors cleanly."""

    class _FakeEmbeddingsAPI:
        def create(self, model: str, input: list[str], dimensions: int):
            return SimpleNamespace(
                data=[
                    SimpleNamespace(index=1, embedding=[0.2] * dimensions),
                    SimpleNamespace(index=0, embedding=[0.1] * dimensions),
                ]
            )

    provider = OpenAIEmbeddingProvider(
        api_key="sk-secret-test-key",
        model="text-embedding-3-small",
        dimensions=1536,
        client=SimpleNamespace(embeddings=_FakeEmbeddingsAPI()),
    )
    vectors = provider.embed_texts(["First text", "Second text"])
    assert len(vectors) == 2
    assert vectors[0][0] == 0.1

    dummy_req = httpx.Request("POST", "https://api.openai.com/v1/embeddings")

    class _TimeoutEmbeddings:
        @staticmethod
        def create(**_kwargs):
            raise APITimeoutError(request=dummy_req)

    class _RateLimitEmbeddings:
        @staticmethod
        def create(**_kwargs):
            resp = httpx.Response(429, request=dummy_req)
            raise RateLimitError("rate limit", response=resp, body=None)

    class _AuthEmbeddings:
        @staticmethod
        def create(**_kwargs):
            resp = httpx.Response(401, request=dummy_req)
            raise AuthenticationError("invalid key", response=resp, body=None)

    for fake_api in (_TimeoutEmbeddings(), _RateLimitEmbeddings(), _AuthEmbeddings()):
        err_provider = OpenAIEmbeddingProvider(
            api_key="sk-secret",
            client=SimpleNamespace(embeddings=fake_api),
        )
        with pytest.raises(EmbeddingProviderError):
            err_provider.embed_texts(["Check-in time"])


def test_invalid_embedding_dimensions_and_empty_inputs() -> None:
    """Empty inputs and invalid vector components fail EmbeddingValidationError."""
    with pytest.raises(EmbeddingValidationError):
        validate_embedding_vector([0.1, 0.2], 1536)
    with pytest.raises(EmbeddingValidationError):
        validate_embedding_vector([float("nan")] * 4, 4)

    provider = GeminiEmbeddingProvider(
        api_key="fake-gemini-key",
        client=SimpleNamespace(models=SimpleNamespace(embed_content=lambda **_kw: None)),
    )
    with pytest.raises(EmbeddingValidationError):
        provider.embed_texts([])
    with pytest.raises(EmbeddingValidationError):
        provider.embed_texts(["   "])


def test_content_hash_comparison_and_needs_embedding() -> None:
    """Content hash detects content, model, and dimension changes accurately."""
    f1 = format_document_for_embedding(
        "Breakfast Timings", "Breakfast is served from 7:00 AM to 10:00 AM."
    )
    f2 = format_document_for_embedding(
        "Breakfast Timings", "Breakfast is served from 7:00 AM to 11:00 AM."
    )
    h1 = compute_chunk_content_hash(f1)
    h2 = compute_chunk_content_hash(f2)
    assert h1 != h2

    chunk_current = SimpleNamespace(
        embedding=[0.1] * 1536,
        content_hash=h1,
        embedding_model="gemini-embedding-2",
        embedding_dimensions=1536,
    )
    assert not chunk_needs_embedding(
        chunk_current, content_hash=h1, model_name="gemini-embedding-2", dimensions=1536
    )
    assert chunk_needs_embedding(
        chunk_current, content_hash=h2, model_name="gemini-embedding-2", dimensions=1536
    )
    assert chunk_needs_embedding(
        chunk_current, content_hash=h1, model_name="text-embedding-3-small", dimensions=1536
    )


def test_batch_processing_skip_unchanged_and_reprocess_modified_chunks(
    db_session: Session,
) -> None:
    """
    Unit test verifying formatting, batching, idempotency, and reprocessing when chunk content
    changes, using a mocked provider and SQLite test session (not proof of pgvector storage).
    """
    process_knowledge_documents(db_session, chunk_size=700, chunk_overlap=100)
    chunks = list(db_session.query(KnowledgeChunk).order_by(KnowledgeChunk.id.asc()).all())
    assert len(chunks) == 5

    provider = _MockFakeEmbeddingProvider(dimensions=1536, model="gemini-embedding-2")
    summary1 = generate_embeddings_for_chunks(
        db_session,
        provider=provider,
        batch_size=2,
        require_pgvector=False,
    )
    assert summary1.total_chunks == 5
    assert summary1.successfully_embedded == 5
    assert summary1.already_embedded == 0
    assert summary1.failed == 0
    assert len(provider.calls) == 3  # batches of 2, 2, 1
    assert provider.calls[0][0].startswith("title: ")
    assert " | text: " in provider.calls[0][0]

    # Re-running immediately skips all 5 unchanged chunks with zero provider calls
    provider.calls.clear()
    summary2 = generate_embeddings_for_chunks(
        db_session,
        provider=provider,
        batch_size=2,
        require_pgvector=False,
    )
    assert summary2.already_embedded == 5
    assert summary2.successfully_embedded == 0
    assert provider.calls == []

    # Modifying one chunk's content triggers embedding only for that chunk
    chunks[0].content = "Updated breakfast schedule: 7:00 AM to 10:00 AM."
    summary3 = generate_embeddings_for_chunks(
        db_session,
        provider=provider,
        batch_size=2,
        require_pgvector=False,
    )
    assert summary3.already_embedded == 4
    assert summary3.successfully_embedded == 1
    assert len(provider.calls) == 1
    assert len(provider.calls[0]) == 1


def test_pgvector_unavailable_guard_raises_clear_error(db_session: Session) -> None:
    """Non-PostgreSQL or missing pgvector extension fails explicitly via PgvectorUnavailableError."""
    status = check_pgvector_status(db_session)
    assert status["extension_available"] is False

    with pytest.raises(PgvectorUnavailableError):
        ensure_pgvector_ready(db_session)
