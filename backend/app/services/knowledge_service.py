"""Database-backed hotel profile and knowledge retrieval services."""

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import DatabaseConnectionError
from app.models.hotel import Hotel
from app.models.knowledge_document import KnowledgeDocument


def get_active_hotel(db: Session) -> Hotel | None:
    """Return the active hotel profile from PostgreSQL."""
    try:
        stmt = select(Hotel).where(Hotel.is_active.is_(True)).order_by(Hotel.id.asc())
        return db.execute(stmt).scalars().first()
    except SQLAlchemyError as exc:
        raise DatabaseConnectionError("Failed to load hotel profile from database.") from exc


def list_knowledge_documents(
    db: Session, category: str | None = None
) -> list[KnowledgeDocument]:
    """Return active knowledge documents, optionally filtered by category."""
    try:
        stmt = select(KnowledgeDocument).where(KnowledgeDocument.is_active.is_(True))
        if category and category.strip():
            normalized_category = category.strip().lower()
            stmt = stmt.where(func.lower(KnowledgeDocument.category) == normalized_category)
        stmt = stmt.order_by(KnowledgeDocument.id.asc())
        return list(db.execute(stmt).scalars().all())
    except SQLAlchemyError as exc:
        raise DatabaseConnectionError("Failed to load knowledge documents from database.") from exc


def get_knowledge_document_by_id(
    db: Session, document_id: int
) -> KnowledgeDocument | None:
    """Return a single active knowledge document by ID."""
    try:
        stmt = select(KnowledgeDocument).where(
            KnowledgeDocument.id == document_id,
            KnowledgeDocument.is_active.is_(True),
        )
        return db.execute(stmt).scalar_one_or_none()
    except SQLAlchemyError as exc:
        raise DatabaseConnectionError("Failed to fetch knowledge document from database.") from exc


def retrieve_matching_knowledge(db: Session, query: str) -> list[KnowledgeDocument]:
    """
    Retrieve relevant active knowledge documents from PostgreSQL using
    deterministic keyword matching (Phase 1 pre-vector lookup).
    """
    normalized = query.strip().lower()
    if not normalized:
        return []

    documents = list_knowledge_documents(db)
    matches: list[KnowledgeDocument] = []

    for doc in documents:
        metadata = doc.chunk_metadata or {}
        keywords = [
            str(kw).strip().lower()
            for kw in metadata.get("keywords", [])
            if str(kw).strip()
        ]
        if any(kw in normalized for kw in keywords):
            matches.append(doc)
            continue

        if doc.slug.lower() in normalized or doc.category.lower() in normalized:
            matches.append(doc)

    return matches
