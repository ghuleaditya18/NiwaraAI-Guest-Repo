"""Knowledge document schemas."""

from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, Field, field_validator


class KnowledgeDocumentResponse(BaseModel):
    """Serialized knowledge document record."""

    id: int
    slug: str
    title: str
    category: str
    content: str
    source: str
    document_type: str
    chunk_index: int
    chunk_metadata: dict[str, Any] | None = None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class KnowledgeListResponse(BaseModel):
    """Collection of active knowledge records."""

    items: list[KnowledgeDocumentResponse]
    total: int
    category: str | None = None


class KnowledgeChunkResponse(BaseModel):
    """Serialized knowledge chunk record."""

    id: int
    document_id: int
    chunk_index: int
    content: str
    character_count: int
    chunk_metadata: dict[str, Any] | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class KnowledgeProcessRequest(BaseModel):
    """Administrative request payload to trigger document chunk processing."""

    document_id: int | None = None
    force: bool = False


class KnowledgeProcessResponse(BaseModel):
    """Administrative processing summary returned by POST /api/v1/knowledge/process."""

    status: str
    documents_found: int
    documents_processed: int
    documents_unchanged: int
    documents_skipped: int
    chunks_created: int
    chunks_updated: int
    chunks_deleted: int
    total_active_chunks: int
    errors: int
    error_details: list[str]
    notice: str


class KnowledgeSearchRequest(BaseModel):
    """Semantic search request payload for POST /api/v1/knowledge/search."""

    query: str = Field(..., min_length=1, max_length=1000)
    top_k: int = Field(default=3, ge=1, le=10)

    @field_validator("query")
    @classmethod
    def validate_query(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if not cleaned:
            raise ValueError("Query must not be empty or whitespace.")
        return cleaned


class KnowledgeSearchResultItem(BaseModel):
    """Single semantic search hit returned from PostgreSQL pgvector."""

    document_id: int
    document_title: str
    chunk_id: int
    content: str
    cosine_distance: float
    similarity_score: float


class KnowledgeSearchResponse(BaseModel):
    """Semantic search response payload for POST /api/v1/knowledge/search."""

    query: str
    embedding_model: str
    status: str
    results: list[KnowledgeSearchResultItem]
    total_results: int
    message: str | None = None
