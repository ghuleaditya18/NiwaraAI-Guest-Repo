"""Knowledge document retrieval and administrative processing endpoints."""

from threading import Lock
from fastapi import APIRouter, Body, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.embeddings.base import (
    EmbeddingConfigurationError,
    EmbeddingProviderError,
    EmbeddingValidationError,
    PgvectorUnavailableError,
)
from app.schemas.knowledge import (
    KnowledgeDocumentResponse,
    KnowledgeListResponse,
    KnowledgeProcessRequest,
    KnowledgeProcessResponse,
    KnowledgeSearchRequest,
    KnowledgeSearchResponse,
    KnowledgeSearchResultItem,
)
from app.services.document_processing_service import process_knowledge_documents
from app.services.knowledge_service import (
    get_knowledge_document_by_id,
    list_knowledge_documents,
)
from app.services.retrieval_service import semantic_search

router = APIRouter(tags=["knowledge"])
_processing_lock = Lock()


@router.get("/knowledge", response_model=KnowledgeListResponse)
def read_knowledge_documents(
    category: str | None = Query(default=None, max_length=80),
    db: Session = Depends(get_db),
) -> KnowledgeListResponse:
    """Return active hotel knowledge documents, optionally filtered by category."""
    docs = list_knowledge_documents(db, category=category)
    items = [KnowledgeDocumentResponse.model_validate(doc) for doc in docs]
    return KnowledgeListResponse(
        items=items,
        total=len(items),
        category=category.strip() if category and category.strip() else None,
    )


@router.get("/knowledge/{document_id}", response_model=KnowledgeDocumentResponse)
def read_knowledge_document(
    document_id: int,
    db: Session = Depends(get_db),
) -> KnowledgeDocumentResponse:
    """Return a single active knowledge document by ID."""
    doc = get_knowledge_document_by_id(db, document_id)
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Knowledge document {document_id} not found.",
        )
    return KnowledgeDocumentResponse.model_validate(doc)


@router.post("/knowledge/process", response_model=KnowledgeProcessResponse)
def process_knowledge_endpoint(
    payload: KnowledgeProcessRequest = Body(default_factory=KnowledgeProcessRequest),
    db: Session = Depends(get_db),
) -> KnowledgeProcessResponse:
    """
    Administrative endpoint to process active knowledge documents into chunks.
    Intended for local development only (authentication is not yet implemented).
    """
    if payload.document_id is not None and payload.document_id <= 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="document_id must be a positive integer.",
        )

    acquired = _processing_lock.acquire(blocking=False)
    if not acquired:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Document processing is already in progress. Please wait for the active run to finish.",
        )

    try:
        summary = process_knowledge_documents(
            db,
            document_id=payload.document_id,
            force=payload.force,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    finally:
        _processing_lock.release()

    if payload.document_id is not None and summary.documents_found == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Active knowledge document {payload.document_id} not found.",
        )

    return KnowledgeProcessResponse(
        status="completed_with_errors" if summary.errors > 0 else "ok",
        documents_found=summary.documents_found,
        documents_processed=summary.documents_processed,
        documents_unchanged=summary.documents_unchanged,
        documents_skipped=summary.documents_skipped,
        chunks_created=summary.chunks_created,
        chunks_updated=summary.chunks_updated,
        chunks_deleted=summary.chunks_deleted,
        total_active_chunks=summary.total_active_chunks,
        errors=summary.errors,
        error_details=summary.error_details,
        notice="Administrative endpoint for local development use only; authentication is not yet implemented.",
    )


@router.post("/knowledge/search", response_model=KnowledgeSearchResponse)
def search_knowledge_endpoint(
    payload: KnowledgeSearchRequest,
    db: Session = Depends(get_db),
) -> KnowledgeSearchResponse:
    """
    Semantic search over PostgreSQL pgvector knowledge chunks using Gemini query embeddings.
    """
    try:
        retrieval = semantic_search(
            db,
            query=payload.query,
            top_k=payload.top_k,
        )
    except EmbeddingValidationError as exc:
        if "must not be empty" in str(exc).lower():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=str(exc),
            ) from exc
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
    except (EmbeddingConfigurationError, PgvectorUnavailableError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except EmbeddingProviderError as exc:
        lowered = str(exc).lower()
        if "timed out" in lowered:
            code = status.HTTP_504_GATEWAY_TIMEOUT
        elif "quota" in lowered or "rate limit" in lowered:
            code = status.HTTP_503_SERVICE_UNAVAILABLE
        else:
            code = status.HTTP_502_BAD_GATEWAY
        raise HTTPException(status_code=code, detail=str(exc)) from exc

    return KnowledgeSearchResponse(
        query=retrieval.query,
        embedding_model=retrieval.embedding_model,
        status=retrieval.status,
        results=[
            KnowledgeSearchResultItem(
                document_id=item.document_id,
                document_title=item.document_title,
                chunk_id=item.chunk_id,
                content=item.content,
                cosine_distance=item.cosine_distance,
                similarity_score=item.similarity_score,
            )
            for item in retrieval.results
        ],
        total_results=len(retrieval.results),
        message=retrieval.message,
    )
