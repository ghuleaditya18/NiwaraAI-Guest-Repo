"""Tests for Phase 2 text normalization, chunking, persistence, and processing API."""

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.routes import knowledge as knowledge_route
from app.models.knowledge_chunk import KnowledgeChunk
from app.models.knowledge_document import KnowledgeDocument
from app.services.document_processing_service import process_knowledge_documents
from app.utils.chunking import chunk_text, normalize_text


def test_empty_and_whitespace_documents() -> None:
    """Empty, None, or whitespace-only inputs produce zero chunks."""
    assert normalize_text(None) == ""
    assert normalize_text("   \r\n\t   ") == ""
    assert chunk_text("") == []
    assert chunk_text("   \n\n\t  ") == []
    assert chunk_text(None) == []


def test_short_document_single_chunk() -> None:
    """Documents shorter than chunk_size produce a single normalized chunk."""
    raw = "  Breakfast   is served from   7:00 AM to 10:00 AM.  \n"
    chunks = chunk_text(raw, chunk_size=700, chunk_overlap=100)
    assert len(chunks) == 1
    assert chunks[0].chunk_index == 0
    assert chunks[0].content == "Breakfast is served from 7:00 AM to 10:00 AM."
    assert chunks[0].character_count == len(chunks[0].content)


def test_long_document_sequential_indexes_and_no_lost_text() -> None:
    """Long text splits into sequential chunks within chunk_size without dropping words."""
    sentences = [
        f"Sentence number {i} explains a clear guideline for guest convenience."
        for i in range(1, 22)
    ]
    full_text = " ".join(sentences)
    chunks = chunk_text(full_text, chunk_size=220, chunk_overlap=45)

    assert len(chunks) > 3
    for idx, chunk in enumerate(chunks):
        assert chunk.chunk_index == idx
        assert 0 < chunk.character_count <= 220
        assert chunk.content == chunk.content.strip()

    # Every original sentence must appear intact or across overlapping chunks.
    combined = " ".join(c.content for c in chunks)
    for i in range(1, 22):
        assert f"Sentence number {i} " in combined


def test_sentence_boundary_splitting() -> None:
    """Chunker prefers splitting cleanly at sentence boundaries over mid-sentence cuts."""
    text = (
        "Guests may check in starting at 2:00 PM at the main reception desk. "
        "Early arrival requests depend on room readiness on the day of arrival. "
        "Standard check-out time is 11:00 AM on the departure morning."
    )
    chunks = chunk_text(text, chunk_size=145, chunk_overlap=30)

    assert len(chunks) >= 2
    assert chunks[0].content.endswith(".")
    assert "Early arrival requests depend on room readiness on the day of arrival." in text


def test_chunk_overlap_preserves_context() -> None:
    """Adjacent chunks share overlapping trailing/leading words when overlap > 0."""
    text = (
        "First section covers arrival timings and desk hours for arriving guests. "
        "Second section covers dining schedule and morning breakfast availability. "
        "Third section covers wireless internet access in guest rooms."
    )
    chunks = chunk_text(text, chunk_size=120, chunk_overlap=35)
    assert len(chunks) >= 2

    # The beginning of chunk 1 must overlap with the tail of chunk 0.
    tail_words = chunks[0].content.split()[-3:]
    assert any(word in chunks[1].content for word in tail_words)


def test_invalid_chunk_config_raises() -> None:
    """chunk_overlap >= chunk_size or non-positive chunk_size must raise ValueError."""
    with pytest.raises(ValueError):
        chunk_text("Some text", chunk_size=0, chunk_overlap=0)
    with pytest.raises(ValueError):
        chunk_text("Some text", chunk_size=100, chunk_overlap=100)
    with pytest.raises(ValueError):
        chunk_text("Some text", chunk_size=100, chunk_overlap=-1)


def test_database_persistence_relationship_and_empty_doc_skip(db_session: Session) -> None:
    """Processing stores KnowledgeChunk rows linked by FK and skips empty documents."""
    empty_doc = KnowledgeDocument(
        slug="test-empty-doc",
        title="Empty Draft",
        category="General",
        content="   \n\t  ",
        source="test_fixture",
        document_type="faq",
        is_active=True,
    )
    db_session.add(empty_doc)
    db_session.commit()

    summary = process_knowledge_documents(db_session, chunk_size=700, chunk_overlap=100)
    assert summary.documents_found == 6  # 5 seeded + 1 empty fixture
    assert summary.documents_processed == 5
    assert summary.documents_skipped == 1
    assert summary.chunks_created == 5
    assert summary.errors == 0

    first_doc = db_session.execute(
        select(KnowledgeDocument).where(KnowledgeDocument.slug == "breakfast")
    ).scalar_one()
    assert len(first_doc.chunks) == 1
    assert first_doc.chunks[0].document_id == first_doc.id
    assert first_doc.chunks[0].character_count == len(first_doc.chunks[0].content)
    assert first_doc.chunks[0].chunk_metadata["document_slug"] == "breakfast"


def test_reprocessing_is_idempotent_without_duplicates(db_session: Session) -> None:
    """Running document processing multiple times creates no duplicate chunks."""
    first_run = process_knowledge_documents(db_session, chunk_size=700, chunk_overlap=100)
    assert first_run.documents_processed == 5
    assert first_run.chunks_created == 5

    second_run = process_knowledge_documents(db_session, chunk_size=700, chunk_overlap=100)
    assert second_run.documents_found == 5
    assert second_run.documents_processed == 0
    assert second_run.documents_unchanged == 5
    assert second_run.chunks_created == 0
    assert second_run.chunks_updated == 0
    assert second_run.total_active_chunks == 5


def test_updating_and_shrinking_document_updates_chunks(db_session: Session) -> None:
    """Changing document content updates existing chunks and deletes surplus chunks cleanly."""
    long_fixture = KnowledgeDocument(
        slug="test-expandable-doc",
        title="Expandable Fixture",
        category="Testing",
        content=(
            "First paragraph explains arrival guidelines in detail for visitors. "
            "Second paragraph covers lobby reception procedures and assistance. "
            "Third paragraph summarizes check-out departure timing reminders."
        ),
        source="test_fixture",
        document_type="guide",
        is_active=True,
    )
    db_session.add(long_fixture)
    db_session.commit()

    # Initial chunking with small chunk size creates multiple chunks
    run1 = process_knowledge_documents(
        db_session,
        document_id=long_fixture.id,
        chunk_size=110,
        chunk_overlap=25,
    )
    assert run1.documents_processed == 1
    assert run1.chunks_created >= 2

    # Shrink document content to fit in a single chunk
    long_fixture.content = "Short updated guideline."
    db_session.commit()

    run2 = process_knowledge_documents(
        db_session,
        document_id=long_fixture.id,
        chunk_size=110,
        chunk_overlap=25,
    )
    assert run2.documents_processed == 1
    assert run2.chunks_updated == 1
    assert run2.chunks_deleted >= 1

    stored_chunks = list(
        db_session.execute(
            select(KnowledgeChunk)
            .where(KnowledgeChunk.document_id == long_fixture.id)
            .order_by(KnowledgeChunk.chunk_index.asc())
        )
        .scalars()
        .all()
    )
    assert len(stored_chunks) == 1
    assert stored_chunks[0].content == "Short updated guideline."


def test_knowledge_process_endpoint_and_concurrency_guard(client: TestClient) -> None:
    """POST /api/v1/knowledge/process validates input, runs idempotently, and blocks concurrent runs."""
    res1 = client.post("/api/v1/knowledge/process", json={})
    assert res1.status_code == 200
    data1 = res1.json()
    assert data1["status"] == "ok"
    assert data1["documents_found"] == 5
    assert data1["documents_processed"] == 5
    assert data1["chunks_created"] == 5
    assert data1["total_active_chunks"] == 5
    assert "local development" in data1["notice"].lower()

    # Second call should find all documents unchanged
    res2 = client.post("/api/v1/knowledge/process", json={})
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["documents_unchanged"] == 5
    assert data2["chunks_created"] == 0

    # Non-existent document_id returns 404
    missing_res = client.post("/api/v1/knowledge/process", json={"document_id": 99999})
    assert missing_res.status_code == 404

    # Invalid document_id returns 422
    invalid_res = client.post("/api/v1/knowledge/process", json={"document_id": 0})
    assert invalid_res.status_code == 422

    # Concurrent processing lock returns 409 Conflict
    acquired = knowledge_route._processing_lock.acquire(blocking=False)
    assert acquired is True
    try:
        conflict_res = client.post("/api/v1/knowledge/process", json={})
        assert conflict_res.status_code == 409
    finally:
        knowledge_route._processing_lock.release()
