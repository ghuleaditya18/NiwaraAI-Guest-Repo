"""Service for generating, validating, and storing chunk embeddings in PostgreSQL."""

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
import logging
from typing import Any
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, joinedload

from app.core.config import Settings, get_settings
from app.core.database import DatabaseConnectionError
from app.embeddings.base import (
    EmbeddingProvider,
    EmbeddingProviderError,
    EmbeddingValidationError,
    PgvectorUnavailableError,
    format_document_for_embedding,
    format_query_for_embedding,
    validate_embedding_vector,
)
from app.embeddings.factory import create_embedding_provider
from app.models.knowledge_chunk import KnowledgeChunk
from app.models.knowledge_document import KnowledgeDocument
from app.utils.chunking import normalize_text

logger = logging.getLogger(__name__)


@dataclass
class EmbeddingGenerationSummary:
    """Summary counters produced by an embedding ingestion run."""

    total_chunks: int = 0
    already_embedded: int = 0
    successfully_embedded: int = 0
    failed: int = 0
    skipped: int = 0
    embedding_model: str = ""
    dimensions: int = 0
    errors: list[str] = field(default_factory=list)


def compute_chunk_content_hash(content: str) -> str:
    """Compute a deterministic SHA-256 digest of chunk content."""
    return hashlib.sha256(content.strip().encode("utf-8")).hexdigest()


def check_pgvector_status(db: Session) -> dict[str, Any]:
    """
    Inspect PostgreSQL server version, pgvector extension availability/installation,
    and whether knowledge_chunks vector columns exist.
    """
    try:
        dialect = db.bind.dialect.name if db.bind is not None else "unknown"
        if dialect != "postgresql":
            return {
                "dialect": dialect,
                "server_version": None,
                "extension_available": False,
                "extension_installed": False,
                "extension_version": None,
                "embedding_column_present": hasattr(KnowledgeChunk, "embedding"),
            }

        server_version = db.execute(text("SELECT version()")).scalar()
        available_row = db.execute(
            text(
                "SELECT name, default_version, installed_version "
                "FROM pg_available_extensions WHERE name = 'vector'"
            )
        ).first()
        column_row = db.execute(
            text(
                "SELECT 1 FROM information_schema.columns "
                "WHERE table_name = 'knowledge_chunks' AND column_name = 'embedding'"
            )
        ).first()

        return {
            "dialect": dialect,
            "server_version": server_version,
            "extension_available": available_row is not None,
            "extension_installed": bool(available_row and available_row[2] is not None),
            "extension_version": available_row[2] if available_row else None,
            "embedding_column_present": column_row is not None,
        }
    except SQLAlchemyError as exc:
        raise DatabaseConnectionError("Failed to inspect PostgreSQL pgvector status.") from exc


def ensure_pgvector_ready(db: Session) -> dict[str, Any]:
    """Verify PostgreSQL pgvector extension and embedding column are ready for storage."""
    status = check_pgvector_status(db)
    if not status["extension_available"]:
        raise PgvectorUnavailableError(
            "The PostgreSQL 'vector' (pgvector) extension is not installed on this PostgreSQL server. "
            "Install pgvector for PostgreSQL 18 on Windows, enable 'CREATE EXTENSION vector;', "
            "and apply the vector column migration before storing embeddings."
        )
    if not status["extension_installed"]:
        raise PgvectorUnavailableError(
            "The 'vector' extension is available on PostgreSQL but not enabled in this database. "
            "Run 'CREATE EXTENSION IF NOT EXISTS vector;' and apply the vector column migration."
        )
    if not status["embedding_column_present"] or not hasattr(KnowledgeChunk, "embedding"):
        raise PgvectorUnavailableError(
            "The 'knowledge_chunks.embedding' VECTOR column is not yet migrated. "
            "Run Alembic migration after enabling pgvector."
        )
    return status


def chunk_needs_embedding(
    chunk: Any,
    *,
    content_hash: str,
    model_name: str,
    dimensions: int,
) -> bool:
    """Return True when a chunk has no matching current embedding for the active model."""
    if getattr(chunk, "embedding", None) is None:
        return True
    if getattr(chunk, "content_hash", None) != content_hash:
        return True
    if getattr(chunk, "embedding_model", None) != model_name:
        return True
    if getattr(chunk, "embedding_dimensions", None) != dimensions:
        return True
    return False


def generate_embeddings_for_chunks(
    db: Session,
    *,
    provider: EmbeddingProvider,
    batch_size: int = 32,
    require_pgvector: bool = True,
) -> EmbeddingGenerationSummary:
    """
    Generate and persist embeddings for active knowledge chunks that are missing
    an embedding or whose content, model, or dimensions changed.
    """
    if batch_size <= 0:
        raise ValueError("batch_size must be a positive integer.")

    if require_pgvector:
        ensure_pgvector_ready(db)

    summary = EmbeddingGenerationSummary(
        embedding_model=provider.model_name,
        dimensions=provider.dimensions,
    )

    try:
        stmt = (
            select(KnowledgeChunk)
            .options(joinedload(KnowledgeChunk.document))
            .join(KnowledgeDocument, KnowledgeChunk.document_id == KnowledgeDocument.id)
            .where(KnowledgeDocument.is_active.is_(True))
            .order_by(KnowledgeChunk.id.asc())
        )
        chunks = list(db.execute(stmt).scalars().all())
    except SQLAlchemyError as exc:
        raise DatabaseConnectionError("Failed to load knowledge chunks.") from exc

    summary.total_chunks = len(chunks)
    pending: list[tuple[Any, str, str]] = []

    for chunk in chunks:
        content = (chunk.content or "").strip()
        if not content:
            summary.skipped += 1
            continue

        doc_title = None
        if getattr(chunk, "document", None) is not None:
            doc_title = chunk.document.title
        elif isinstance(chunk.chunk_metadata, dict):
            doc_title = chunk.chunk_metadata.get("document_title")

        formatted_text = format_document_for_embedding(doc_title, content)
        content_hash = compute_chunk_content_hash(formatted_text)
        if not chunk_needs_embedding(
            chunk,
            content_hash=content_hash,
            model_name=provider.model_name,
            dimensions=provider.dimensions,
        ):
            summary.already_embedded += 1
            continue

        pending.append((chunk, formatted_text, content_hash))

    for offset in range(0, len(pending), batch_size):
        batch = pending[offset : offset + batch_size]
        texts = [item[1] for item in batch]

        try:
            vectors = provider.embed_texts(texts)
            if len(vectors) != len(batch):
                raise EmbeddingValidationError(
                    f"Batch size mismatch: expected {len(batch)} vectors, got {len(vectors)}."
                )

            now = datetime.now(timezone.utc)
            for (chunk, _formatted, content_hash), vector in zip(batch, vectors):
                validated = validate_embedding_vector(vector, provider.dimensions)
                chunk.embedding = validated
                chunk.embedding_model = provider.model_name
                chunk.embedding_dimensions = provider.dimensions
                chunk.embedded_at = now
                chunk.content_hash = content_hash

            db.commit()
            summary.successfully_embedded += len(batch)
        except (EmbeddingProviderError, EmbeddingValidationError) as exc:
            db.rollback()
            # If a multi-item batch failed, fall back to individual chunks so valid chunks still succeed.
            if len(batch) > 1:
                for chunk, formatted_text, content_hash in batch:
                    try:
                        vector = provider.embed_text(formatted_text)
                        validated = validate_embedding_vector(vector, provider.dimensions)
                        chunk.embedding = validated
                        chunk.embedding_model = provider.model_name
                        chunk.embedding_dimensions = provider.dimensions
                        chunk.embedded_at = datetime.now(timezone.utc)
                        chunk.content_hash = content_hash
                        db.commit()
                        summary.successfully_embedded += 1
                    except (EmbeddingProviderError, EmbeddingValidationError, SQLAlchemyError) as item_exc:
                        db.rollback()
                        summary.failed += 1
                        summary.errors.append(f"Chunk {chunk.id}: {item_exc}")
                        logger.error("Chunk %s embedding failed: %s", chunk.id, item_exc)
            else:
                summary.failed += len(batch)
                summary.errors.append(str(exc))
                logger.error("Embedding batch failed: %s", exc)
        except SQLAlchemyError as exc:
            db.rollback()
            summary.failed += len(batch)
            summary.errors.append("Database error while storing embedding batch.")
            logger.error("Database commit failed during embedding batch: %s", type(exc).__name__)

    return summary


def verify_vector_storage(db: Session) -> dict[str, Any]:
    """Inspect actual stored chunks, embeddings, models, dimensions, hashes, and timestamps."""
    pg_status = check_pgvector_status(db)
    chunks = list(
        db.execute(select(KnowledgeChunk).order_by(KnowledgeChunk.id.asc()))
        .scalars()
        .all()
    )
    embedded_chunks = [c for c in chunks if c.embedding is not None]
    models = sorted({c.embedding_model for c in embedded_chunks if c.embedding_model})
    dimensions = sorted(
        {c.embedding_dimensions for c in embedded_chunks if c.embedding_dimensions is not None}
    )

    records = [
        {
            "id": c.id,
            "document_id": c.document_id,
            "chunk_index": c.chunk_index,
            "has_embedding": c.embedding is not None,
            "actual_vector_length": len(c.embedding) if c.embedding is not None else 0,
            "embedding_model": c.embedding_model,
            "embedding_dimensions": c.embedding_dimensions,
            "content_hash": c.content_hash,
            "embedded_at": c.embedded_at.isoformat() if c.embedded_at else None,
        }
        for c in chunks
    ]

    return {
        "pg_status": pg_status,
        "total_chunks": len(chunks),
        "embedded_chunks": len(embedded_chunks),
        "models": models,
        "dimensions": dimensions,
        "records": records,
    }


def generate_query_embedding(
    query: str,
    *,
    provider: EmbeddingProvider | None = None,
    settings: Settings | None = None,
) -> tuple[str, list[float], str]:
    """
    Validate, normalize, format, and embed a guest search query using the
    configured embedding provider and dimensionality.
    Returns (normalized_query, validated_vector, model_name).
    """
    normalized_query = normalize_text(query)
    if not normalized_query:
        raise EmbeddingValidationError("Search query must not be empty.")

    resolved_provider = provider if provider is not None else create_embedding_provider(settings)
    formatted_query = format_query_for_embedding(normalized_query)
    vector = resolved_provider.embed_text(formatted_query)
    validated = validate_embedding_vector(vector, resolved_provider.dimensions)
    return normalized_query, validated, resolved_provider.model_name


def cosine_distance_search(
    db: Session,
    *,
    query_vector: Sequence[float],
    expected_dimensions: int = 1536,
    limit: int = 5,
) -> list[tuple[KnowledgeChunk, float]]:
    """
    Execute a basic cosine-distance similarity query against pgvector.
    Intended strictly for Phase 3 storage verification (not wired to guest chat yet).
    """
    ensure_pgvector_ready(db)
    validated_query = validate_embedding_vector(query_vector, expected_dimensions)

    distance_expr = KnowledgeChunk.embedding.cosine_distance(validated_query)
    stmt = (
        select(KnowledgeChunk, distance_expr.label("distance"))
        .join(KnowledgeDocument, KnowledgeChunk.document_id == KnowledgeDocument.id)
        .where(
            KnowledgeDocument.is_active.is_(True),
            KnowledgeChunk.embedding.is_not(None),
        )
        .order_by(distance_expr.asc())
        .limit(limit)
    )
    rows = db.execute(stmt).all()
    return [(row[0], float(row[1])) for row in rows]
