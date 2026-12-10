"""Orchestration service for grounded response generation over retrieved hotel chunks."""

from collections.abc import Sequence
from dataclasses import dataclass, field
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.embeddings.base import EmbeddingProvider
from app.llm.base import LLMProvider, LLMValidationError
from app.llm.gemini_provider import create_llm_provider
from app.llm.prompt_templates import SYSTEM_INSTRUCTIONS, format_retrieved_context
from app.services.retrieval_service import (
    RetrievalResultItem,
    SemanticRetrievalResult,
    semantic_search,
)
from app.utils.chunking import normalize_text

UNAVAILABLE_FALLBACK_ANSWER = (
    "I do not have verified hotel information for that question right now. "
    "Please contact hotel reception (available 24/7) for accurate assistance."
)


@dataclass(frozen=True)
class GenerationSource:
    """Source attribution metadata for a retrieved chunk used during generation."""

    document_id: int
    document_title: str
    chunk_id: int
    similarity_score: float


@dataclass
class GenerationResult:
    """Structured output returned by the Phase 5 grounded generation service."""

    answer: str
    model: str
    status: str
    sources: list[GenerationSource] = field(default_factory=list)


def generate_grounded_answer(
    *,
    question: str,
    retrieved_results: Sequence[RetrievalResultItem],
    provider: LLMProvider | None = None,
    settings: Settings | None = None,
) -> GenerationResult:
    """
    Validate question and retrieved context, then generate a grounded answer via Gemini.
    If retrieved_results is empty, returns a safe fallback without calling the LLM API.
    """
    resolved_settings = settings if settings is not None else get_settings()
    normalized_question = normalize_text(question)
    if not normalized_question:
        raise LLMValidationError("Guest question must not be empty.")

    formatted_context, included_items = format_retrieved_context(
        retrieved_results,
        max_chars=resolved_settings.llm_max_context_chars,
    )

    if not formatted_context or not included_items:
        return GenerationResult(
            answer=UNAVAILABLE_FALLBACK_ANSWER,
            model=provider.model_name if provider is not None else resolved_settings.gemini_generation_model,
            status="fallback",
            sources=[],
        )

    resolved_provider = (
        provider if provider is not None else create_llm_provider(resolved_settings)
    )

    generated_text = resolved_provider.generate_answer(
        question=normalized_question,
        context=formatted_context,
        system_instruction=SYSTEM_INSTRUCTIONS,
    )
    cleaned_answer = generated_text.strip()
    if not cleaned_answer:
        raise LLMValidationError("Generated response must not be empty.")

    sources = [
        GenerationSource(
            document_id=item.document_id,
            document_title=item.document_title,
            chunk_id=item.chunk_id,
            similarity_score=item.similarity_score,
        )
        for item in included_items
    ]

    return GenerationResult(
        answer=cleaned_answer,
        model=resolved_provider.model_name,
        status="success",
        sources=sources,
    )


def retrieve_and_generate(
    db: Session,
    *,
    query: str,
    top_k: int | None = None,
    min_similarity: float | None = None,
    embedding_provider: EmbeddingProvider | None = None,
    llm_provider: LLMProvider | None = None,
    settings: Settings | None = None,
    require_pgvector: bool = True,
) -> tuple[SemanticRetrievalResult, GenerationResult]:
    """
    Run Phase 4 semantic retrieval and Phase 5 grounded Gemini generation.
    Skips LLM API calls whenever retrieval yields no relevant matches.
    """
    resolved_settings = settings if settings is not None else get_settings()

    retrieval = semantic_search(
        db,
        query=query,
        top_k=top_k,
        min_similarity=min_similarity,
        provider=embedding_provider,
        settings=resolved_settings,
        require_pgvector=require_pgvector,
    )

    if retrieval.status != "matches_found" or not retrieval.results:
        model_name = (
            llm_provider.model_name
            if llm_provider is not None
            else resolved_settings.gemini_generation_model
        )
        return retrieval, GenerationResult(
            answer=UNAVAILABLE_FALLBACK_ANSWER,
            model=model_name,
            status="fallback",
            sources=[],
        )

    generation = generate_grounded_answer(
        question=retrieval.query,
        retrieved_results=retrieval.results,
        provider=llm_provider,
        settings=resolved_settings,
    )
    return retrieval, generation
