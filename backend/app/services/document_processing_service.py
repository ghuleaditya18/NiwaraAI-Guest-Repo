"""Service responsible for normalizing, chunking, and persisting knowledge chunks."""

from dataclasses import dataclass, field
import hashlib
from sqlalchemy import delete, func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import DatabaseConnectionError
from app.models.knowledge_chunk import KnowledgeChunk
from app.models.knowledge_document import KnowledgeDocument
from app.utils.chunking import chunk_text, normalize_text, validate_chunk_config


@dataclass
class ProcessingSummary:
    """Aggregated statistics returned after processing knowledge documents."""

    documents_found: int = 0
    documents_processed: int = 0
    documents_unchanged: int = 0
    documents_skipped: int = 0
    chunks_created: int = 0
    chunks_updated: int = 0
    chunks_deleted: int = 0
    total_active_chunks: int = 0
    errors: int = 0
    error_details: list[str] = field(default_factory=list)


def _compute_content_hash(normalized_text: str) -> str:
    return hashlib.sha256(normalized_text.encode("utf-8")).hexdigest()


def _chunks_match_existing(
    existing_chunks: list[KnowledgeChunk],
    generated_chunks: list,
    *,
    source_hash: str,
    chunk_size: int,
    chunk_overlap: int,
) -> bool:
    if len(existing_chunks) != len(generated_chunks):
        return False

    for existing, generated in zip(existing_chunks, generated_chunks):
        meta = existing.chunk_metadata or {}
        if existing.chunk_index != generated.chunk_index:
            return False
        if existing.content != generated.content:
            return False
        if existing.character_count != generated.character_count:
            return False
        if meta.get("source_content_hash") != source_hash:
            return False
        if meta.get("chunk_size") != chunk_size or meta.get("chunk_overlap") != chunk_overlap:
            return False

    return True


def _process_single_document(
    db: Session,
    document: KnowledgeDocument,
    *,
    chunk_size: int,
    chunk_overlap: int,
    force: bool = False,
) -> tuple[str, int, int, int]:
    """
    Process one KnowledgeDocument inside the active transaction.
    Returns (outcome, created_count, updated_count, deleted_count)
    where outcome is 'processed', 'unchanged', or 'skipped'.
    """
    normalized = normalize_text(document.content)

    existing_chunks = list(
        db.execute(
            select(KnowledgeChunk)
            .where(KnowledgeChunk.document_id == document.id)
            .order_by(KnowledgeChunk.chunk_index.asc())
        )
        .scalars()
        .all()
    )

    if not normalized:
        deleted = 0
        if existing_chunks:
            db.execute(
                delete(KnowledgeChunk).where(KnowledgeChunk.document_id == document.id)
            )
            deleted = len(existing_chunks)
        return ("skipped", 0, 0, deleted)

    generated = chunk_text(
        normalized,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    if not generated:
        return ("skipped", 0, 0, 0)

    source_hash = _compute_content_hash(normalized)

    if not force and _chunks_match_existing(
        existing_chunks,
        generated,
        source_hash=source_hash,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    ):
        return ("unchanged", 0, 0, 0)

    existing_by_index = {chunk.chunk_index: chunk for chunk in existing_chunks}
    created = 0
    updated = 0
    deleted = 0

    # Remove surplus chunks first if the document shrunk.
    new_count = len(generated)
    for existing in existing_chunks:
        if existing.chunk_index >= new_count:
            db.delete(existing)
            deleted += 1

    for chunk in generated:
        metadata = {
            "document_slug": document.slug,
            "document_title": document.title,
            "category": document.category,
            "source": document.source,
            "document_type": document.document_type,
            "chunk_index": chunk.chunk_index,
            "chunk_count": new_count,
            "chunk_size": chunk_size,
            "chunk_overlap": chunk_overlap,
            "source_content_hash": source_hash,
        }
        existing = existing_by_index.get(chunk.chunk_index)
        if existing is not None:
            existing.content = chunk.content
            existing.character_count = chunk.character_count
            existing.chunk_metadata = metadata
            updated += 1
        else:
            db.add(
                KnowledgeChunk(
                    document_id=document.id,
                    chunk_index=chunk.chunk_index,
                    content=chunk.content,
                    character_count=chunk.character_count,
                    chunk_metadata=metadata,
                )
            )
            created += 1

    return ("processed", created, updated, deleted)


def process_knowledge_documents(
    db: Session,
    *,
    document_id: int | None = None,
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
    force: bool = False,
) -> ProcessingSummary:
    """
    Load active KnowledgeDocuments from PostgreSQL, generate normalized chunks,
    and persist updates idempotently without creating duplicate chunk rows.
    """
    settings = get_settings()
    resolved_size = settings.chunk_size if chunk_size is None else chunk_size
    resolved_overlap = settings.chunk_overlap if chunk_overlap is None else chunk_overlap
    validate_chunk_config(resolved_size, resolved_overlap)

    try:
        stmt = select(KnowledgeDocument).where(KnowledgeDocument.is_active.is_(True))
        if document_id is not None:
            stmt = stmt.where(KnowledgeDocument.id == document_id)
        stmt = stmt.order_by(KnowledgeDocument.id.asc())
        documents = list(db.execute(stmt).scalars().all())
    except SQLAlchemyError as exc:
        raise DatabaseConnectionError(
            "Failed to load knowledge documents for processing."
        ) from exc

    summary = ProcessingSummary(documents_found=len(documents))

    for doc in documents:
        try:
            with db.begin_nested():
                outcome, created, updated, deleted = _process_single_document(
                    db,
                    doc,
                    chunk_size=resolved_size,
                    chunk_overlap=resolved_overlap,
                    force=force,
                )
            if outcome == "processed":
                summary.documents_processed += 1
            elif outcome == "unchanged":
                summary.documents_unchanged += 1
            else:
                summary.documents_skipped += 1
            summary.chunks_created += created
            summary.chunks_updated += updated
            summary.chunks_deleted += deleted
        except Exception as exc:  # noqa: BLE001
            summary.errors += 1
            summary.error_details.append(f"Document {doc.id} ({doc.slug}): {exc}")

    try:
        db.commit()
        total_chunks = db.scalar(
            select(func.count(KnowledgeChunk.id))
            .join(KnowledgeDocument, KnowledgeChunk.document_id == KnowledgeDocument.id)
            .where(KnowledgeDocument.is_active.is_(True))
        )
        summary.total_active_chunks = int(total_chunks or 0)
    except SQLAlchemyError as exc:
        db.rollback()
        raise DatabaseConnectionError(
            "Failed to commit processed knowledge chunks to database."
        ) from exc

    return summary
