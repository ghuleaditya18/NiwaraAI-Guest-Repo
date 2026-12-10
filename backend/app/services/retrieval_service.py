"""Semantic search and pgvector retrieval service for hotel knowledge chunks."""

from collections.abc import Sequence
from dataclasses import dataclass, field
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import DatabaseConnectionError
from app.embeddings.base import (
    EmbeddingProvider,
    EmbeddingValidationError,
    validate_embedding_vector,
)
from app.embeddings.embedding_service import (
    ensure_pgvector_ready,
    generate_query_embedding,
)
from app.models.knowledge_chunk import KnowledgeChunk
from app.models.knowledge_document import KnowledgeDocument
from app.utils.chunking import normalize_text

MIN_TOP_K = 1
MAX_TOP_K = 10


@dataclass(frozen=True)
class RetrievalResultItem:
    """Single retrieved knowledge chunk with pgvector distance and similarity score."""

    document_id: int
    document_title: str
    document_slug: str
    category: str
    chunk_id: int
    chunk_index: int
    content: str
    cosine_distance: float
    similarity_score: float


@dataclass
class SemanticRetrievalResult:
    """Structured output returned by semantic_search."""

    query: str
    embedding_model: str
    top_k: int
    min_similarity: float
    status: str
    results: list[RetrievalResultItem] = field(default_factory=list)
    total_chunks_checked: int = 0
    message: str | None = None


def validate_retrieval_params(top_k: int, min_similarity: float) -> None:
    """Validate Top-K and minimum similarity threshold bounds."""
    if top_k < MIN_TOP_K or top_k > MAX_TOP_K:
        raise ValueError(f"top_k must be between {MIN_TOP_K} and {MAX_TOP_K}.")
    if min_similarity < 0.0 or min_similarity > 1.0:
        raise ValueError("min_similarity must be between 0.0 and 1.0.")


def count_embedded_chunks(db: Session) -> int:
    """Count active knowledge chunks that currently hold stored embeddings."""
    try:
        stmt = (
            select(func.count(KnowledgeChunk.id))
            .join(KnowledgeDocument, KnowledgeChunk.document_id == KnowledgeDocument.id)
            .where(
                KnowledgeDocument.is_active.is_(True),
                KnowledgeChunk.embedding.is_not(None),
            )
        )
        return int(db.scalar(stmt) or 0)
    except SQLAlchemyError as exc:
        raise DatabaseConnectionError("Failed to query embedded knowledge chunks.") from exc


def search_chunks_by_vector(
    db: Session,
    *,
    query_vector: Sequence[float],
    expected_dimensions: int = 1536,
    top_k: int = 3,
    min_similarity: float = 0.72,
    require_pgvector: bool = True,
) -> list[RetrievalResultItem]:
    """
    Search knowledge_chunks using PostgreSQL pgvector cosine distance,
    joined with knowledge_documents, filtered by similarity threshold,
    and ordered by ascending cosine distance (descending similarity).
    """
    validate_retrieval_params(top_k, min_similarity)
    if require_pgvector:
        ensure_pgvector_ready(db)

    validated_query = validate_embedding_vector(query_vector, expected_dimensions)
    max_distance = 1.0 - min_similarity

    try:
        distance_expr = KnowledgeChunk.embedding.cosine_distance(validated_query)
        stmt = (
            select(
                KnowledgeChunk,
                KnowledgeDocument,
                distance_expr.label("cosine_distance"),
            )
            .join(KnowledgeDocument, KnowledgeChunk.document_id == KnowledgeDocument.id)
            .where(
                KnowledgeDocument.is_active.is_(True),
                KnowledgeChunk.embedding.is_not(None),
                distance_expr <= max_distance,
            )
            .order_by(distance_expr.asc())
            .limit(top_k)
        )
        rows = db.execute(stmt).all()
    except SQLAlchemyError as exc:
        raise DatabaseConnectionError(
            "Database error during vector similarity search."
        ) from exc

    results: list[RetrievalResultItem] = []
    for chunk, doc, raw_distance in rows:
        distance = float(raw_distance)
        similarity = 1.0 - distance
        results.append(
            RetrievalResultItem(
                document_id=doc.id,
                document_title=doc.title,
                document_slug=doc.slug,
                category=doc.category,
                chunk_id=chunk.id,
                chunk_index=chunk.chunk_index,
                content=chunk.content,
                cosine_distance=round(distance, 6),
                similarity_score=round(similarity, 6),
            )
        )

    return results


def semantic_search(
    db: Session,
    *,
    query: str,
    top_k: int | None = None,
    min_similarity: float | None = None,
    provider: EmbeddingProvider | None = None,
    settings: Settings | None = None,
    require_pgvector: bool = True,
) -> SemanticRetrievalResult:
    """
    End-to-end semantic retrieval:
    1. Validate and normalize the guest query.
    2. Validate Top-K and similarity threshold parameters.
    3. Verify pgvector and embedded chunk availability in PostgreSQL.
    4. Generate query embedding via configured Gemini provider.
    5. Retrieve Top-K matching chunks ordered by ascending cosine distance.
    """
    resolved_settings = settings if settings is not None else get_settings()
    resolved_top_k = resolved_settings.retrieval_top_k if top_k is None else top_k
    resolved_threshold = (
        resolved_settings.retrieval_min_similarity
        if min_similarity is None
        else min_similarity
    )
    validate_retrieval_params(resolved_top_k, resolved_threshold)

    normalized_query = normalize_text(query)
    if not normalized_query:
        raise EmbeddingValidationError("Search query must not be empty.")

    if require_pgvector:
        ensure_pgvector_ready(db)

    embedded_count = count_embedded_chunks(db)
    model_name = (
        provider.model_name if provider is not None else resolved_settings.embedding_model
    )
    if embedded_count == 0:
        return SemanticRetrievalResult(
            query=normalized_query,
            embedding_model=model_name,
            top_k=resolved_top_k,
            min_similarity=resolved_threshold,
            status="no_chunks_available",
            results=[],
            total_chunks_checked=0,
            message="No embedded knowledge chunks are currently available for search.",
        )

    normalized_query, query_vector, active_model = generate_query_embedding(
        normalized_query,
        provider=provider,
        settings=resolved_settings,
    )

    expected_dims = (
        provider.dimensions
        if provider is not None
        else resolved_settings.embedding_dimensions
    )
    matches = search_chunks_by_vector(
        db,
        query_vector=query_vector,
        expected_dimensions=expected_dims,
        top_k=resolved_top_k,
        min_similarity=resolved_threshold,
        require_pgvector=require_pgvector,
    )

    if not matches:
        return SemanticRetrievalResult(
            query=normalized_query,
            embedding_model=active_model,
            top_k=resolved_top_k,
            min_similarity=resolved_threshold,
            status="no_relevant_matches",
            results=[],
            total_chunks_checked=embedded_count,
            message="No hotel knowledge records met the minimum similarity threshold.",
        )

    return SemanticRetrievalResult(
        query=normalized_query,
        embedding_model=active_model,
        top_k=resolved_top_k,
        min_similarity=resolved_threshold,
        status="matches_found",
        results=matches,
        total_chunks_checked=embedded_count,
        message=None,
    )
