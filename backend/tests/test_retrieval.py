"""Unit tests for Phase 4 semantic retrieval service, scoring, validation, and API."""

from collections.abc import Generator
from types import SimpleNamespace
from fastapi.testclient import TestClient
import pytest
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.database import DatabaseConnectionError, get_db
from app.embeddings.base import (
    EmbeddingConfigurationError,
    EmbeddingProvider,
    EmbeddingProviderError,
    EmbeddingValidationError,
)
from app.embeddings.embedding_service import generate_query_embedding
from app.main import create_app
from app.models.knowledge_chunk import KnowledgeChunk
from app.services import retrieval_service
from app.services.document_processing_service import process_knowledge_documents
from app.services.retrieval_service import (
    RetrievalResultItem,
    SemanticRetrievalResult,
    search_chunks_by_vector,
    semantic_search,
    validate_retrieval_params,
)


class _MockQueryProvider(EmbeddingProvider):
    """Test double returning deterministic vectors based on query keywords."""

    def __init__(self, dimensions: int = 1536) -> None:
        self._dimensions = dimensions
        self.queries_seen: list[str] = []

    @property
    def provider_name(self) -> str:
        return "mock"

    @property
    def model_name(self) -> str:
        return "gemini-embedding-2"

    @property
    def dimensions(self) -> int:
        return self._dimensions

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        self.queries_seen.extend(texts)
        return [[0.5] * self._dimensions for _ in texts]


def _make_sample_hits() -> list[RetrievalResultItem]:
    """Sample pre-sorted hits returned by mocked pgvector query helper."""
    return [
        RetrievalResultItem(
            document_id=1,
            document_title="Breakfast Timings",
            document_slug="breakfast",
            category="Dining",
            chunk_id=1,
            chunk_index=0,
            content="Breakfast is served from 7:00 AM to 10:00 AM.",
            cosine_distance=0.165,
            similarity_score=0.835,
        ),
        RetrievalResultItem(
            document_id=2,
            document_title="Check-in Information",
            document_slug="checkin",
            category="Arrival",
            chunk_id=2,
            chunk_index=0,
            content="Standard check-in time begins at 2:00 PM.",
            cosine_distance=0.33,
            similarity_score=0.67,
        ),
        RetrievalResultItem(
            document_id=5,
            document_title="Reception Availability",
            document_slug="reception",
            category="Front Desk",
            chunk_id=5,
            chunk_index=0,
            content="Reception is available 24/7 for guest assistance.",
            cosine_distance=0.35,
            similarity_score=0.65,
        ),
    ]


def test_query_embedding_normalization_formatting_and_dimension_validation() -> None:
    """Query embedding normalizes whitespace, applies asymmetric query prefix, and validates dims."""
    provider = _MockQueryProvider(dimensions=1536)
    norm_q, vec, model = generate_query_embedding(
        "   What   time   is   breakfast? \n ",
        provider=provider,
    )
    assert norm_q == "What time is breakfast?"
    assert model == "gemini-embedding-2"
    assert len(vec) == 1536
    assert provider.queries_seen == ["task: search result | query: What time is breakfast?"]

    # Wrong vector dimensions returned by provider must fail EmbeddingValidationError
    class _WrongDimProvider(_MockQueryProvider):
        def embed_texts(self, texts: list[str]) -> list[list[float]]:
            return [[0.1] * 512 for _ in texts]

    with pytest.raises(EmbeddingValidationError):
        generate_query_embedding("Check-in time", provider=_WrongDimProvider())


def test_retrieval_parameter_validation() -> None:
    """Top-K and similarity threshold validate allowed bounds."""
    validate_retrieval_params(1, 0.0)
    validate_retrieval_params(10, 1.0)
    with pytest.raises(ValueError):
        validate_retrieval_params(0, 0.72)
    with pytest.raises(ValueError):
        validate_retrieval_params(11, 0.72)
    with pytest.raises(ValueError):
        validate_retrieval_params(3, -0.1)
    with pytest.raises(ValueError):
        validate_retrieval_params(3, 1.2)


def test_semantic_search_exact_similar_and_paraphrased_queries(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify exact, semantically similar, and paraphrased queries return ordered matches."""
    process_knowledge_documents(db_session)
    for chunk in db_session.query(KnowledgeChunk).all():
        chunk.embedding = [0.5] * 1536
    db_session.commit()

    def _fake_vector_search(
        _db, *, query_vector, expected_dimensions, top_k, min_similarity, require_pgvector
    ):
        hits = [h for h in _make_sample_hits() if h.similarity_score >= min_similarity]
        hits.sort(key=lambda item: item.cosine_distance)
        return hits[:top_k]

    monkeypatch.setattr(retrieval_service, "search_chunks_by_vector", _fake_vector_search)
    provider = _MockQueryProvider(dimensions=1536)

    for query_text in (
        "Breakfast is served from 7:00 AM to 10:00 AM.",  # exact wording
        "What time is breakfast served?",                 # semantically similar
        "When can guests have their morning meal?",       # different wording, same meaning
    ):
        result = semantic_search(
            db_session,
            query=query_text,
            top_k=3,
            min_similarity=0.72,
            provider=provider,
            require_pgvector=False,
        )
        assert result.status == "matches_found"
        assert len(result.results) == 1
        assert result.results[0].document_title == "Breakfast Timings"
        assert result.results[0].similarity_score == pytest.approx(
            1.0 - result.results[0].cosine_distance, abs=1e-6
        )


def test_top_k_limiting_similarity_ordering_and_threshold_filtering(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Top-K limits result count, preserves descending similarity order, and filters low scores."""
    process_knowledge_documents(db_session)
    for chunk in db_session.query(KnowledgeChunk).all():
        chunk.embedding = [0.5] * 1536
    db_session.commit()

    def _fake_vector_search(
        _db, *, query_vector, expected_dimensions, top_k, min_similarity, require_pgvector
    ):
        hits = [h for h in _make_sample_hits() if h.similarity_score >= min_similarity]
        hits.sort(key=lambda item: item.cosine_distance)
        return hits[:top_k]

    monkeypatch.setattr(retrieval_service, "search_chunks_by_vector", _fake_vector_search)
    provider = _MockQueryProvider(dimensions=1536)

    # Low threshold -> all 3 hits, capped by top_k=2, sorted by similarity desc
    limited = semantic_search(
        db_session,
        query="hotel information",
        top_k=2,
        min_similarity=0.60,
        provider=provider,
        require_pgvector=False,
    )
    assert len(limited.results) == 2
    assert limited.results[0].similarity_score >= limited.results[1].similarity_score

    # High threshold -> no relevant matches
    no_match = semantic_search(
        db_session,
        query="helicopter rental price",
        top_k=3,
        min_similarity=0.90,
        provider=provider,
        require_pgvector=False,
    )
    assert no_match.status == "no_relevant_matches"
    assert no_match.results == []


def test_no_chunks_available_skips_embedding_api_call(db_session: Session) -> None:
    """When 0 chunks have stored embeddings, semantic_search returns no_chunks_available."""
    process_knowledge_documents(db_session)  # chunks exist, embedding is None
    provider = _MockQueryProvider(dimensions=1536)

    result = semantic_search(
        db_session,
        query="What time is breakfast?",
        provider=provider,
        require_pgvector=False,
    )
    assert result.status == "no_chunks_available"
    assert result.results == []
    assert provider.queries_seen == []


def test_search_endpoint_validation_and_success(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """POST /api/v1/knowledge/search validates input and serializes retrieval results."""
    # Empty & whitespace queries -> 422
    assert client.post("/api/v1/knowledge/search", json={"query": ""}).status_code == 422
    assert client.post("/api/v1/knowledge/search", json={"query": "   \n\t  "}).status_code == 422

    # Invalid top_k -> 422
    assert (
        client.post("/api/v1/knowledge/search", json={"query": "breakfast", "top_k": 0}).status_code
        == 422
    )
    assert (
        client.post("/api/v1/knowledge/search", json={"query": "breakfast", "top_k": 11}).status_code
        == 422
    )

    def _mock_semantic_search(_db, *, query: str, top_k: int):
        return SemanticRetrievalResult(
            query=query,
            embedding_model="gemini-embedding-2",
            top_k=top_k,
            min_similarity=0.72,
            status="matches_found",
            results=[_make_sample_hits()[0]],
            total_chunks_checked=5,
        )

    monkeypatch.setattr("app.api.routes.knowledge.semantic_search", _mock_semantic_search)
    res = client.post(
        "/api/v1/knowledge/search",
        json={"query": "  When is   breakfast? ", "top_k": 3},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["query"] == "When is breakfast?"
    assert body["embedding_model"] == "gemini-embedding-2"
    assert body["status"] == "matches_found"
    assert body["total_results"] == 1
    assert body["results"][0]["document_title"] == "Breakfast Timings"
    assert body["results"][0]["similarity_score"] == 0.835


def test_search_endpoint_handles_provider_dimension_and_db_errors(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """API returns safe HTTP error codes on config, auth, quota, timeout, dimension, and DB failures."""

    def _raise_config(_db, **_kwargs):
        raise EmbeddingConfigurationError("GEMINI_API_KEY is not configured.")

    def _raise_auth(_db, **_kwargs):
        raise EmbeddingProviderError("Gemini API authentication failed.")

    def _raise_quota(_db, **_kwargs):
        raise EmbeddingProviderError("Gemini API quota exhausted.")

    def _raise_timeout(_db, **_kwargs):
        raise EmbeddingProviderError("Gemini embedding request timed out.")

    def _raise_bad_dims(_db, **_kwargs):
        raise EmbeddingValidationError("Expected 1536 embedding dimensions, got 768.")

    def _raise_db(_db, **_kwargs):
        raise DatabaseConnectionError("Database connectivity check failed.")

    for fn, expected_code in (
        (_raise_config, 503),
        (_raise_auth, 502),
        (_raise_quota, 503),
        (_raise_timeout, 504),
        (_raise_bad_dims, 502),
        (_raise_db, 503),
    ):
        monkeypatch.setattr("app.api.routes.knowledge.semantic_search", fn)
        res = client.post("/api/v1/knowledge/search", json={"query": "breakfast", "top_k": 3})
        assert res.status_code == expected_code


def test_search_chunks_by_vector_wraps_sqlalchemy_error() -> None:
    """Database errors during pgvector query raise DatabaseConnectionError cleanly."""

    class _BrokenSession:
        def execute(self, *_args, **_kwargs):
            raise OperationalError("SELECT", {}, Exception("connection lost"))

    with pytest.raises(DatabaseConnectionError):
        search_chunks_by_vector(
            _BrokenSession(),  # type: ignore[arg-type]
            query_vector=[0.1] * 1536,
            expected_dimensions=1536,
            top_k=3,
            min_similarity=0.72,
            require_pgvector=False,
        )
