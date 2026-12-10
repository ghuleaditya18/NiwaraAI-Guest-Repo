"""CLI tool to verify Gemini contextual generation and grounded RAG retrieval."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from app.core.config import get_settings
from app.core.database import get_session_factory
from app.embeddings.base import (
    EmbeddingConfigurationError,
    EmbeddingProviderError,
    EmbeddingValidationError,
)
from app.llm.base import (
    LLMConfigurationError,
    LLMProviderError,
    LLMValidationError,
)
from app.llm.gemini_provider import create_llm_provider
from app.llm.generation_service import retrieve_and_generate
from app.llm.prompt_templates import SYSTEM_INSTRUCTIONS


def _run_smoke_test() -> int:
    """Verify Gemini generation model connectivity with a single lightweight call."""
    settings = get_settings()
    try:
        provider = create_llm_provider(settings)
        answer = provider.generate_answer(
            question="Confirm readiness with the single word OK.",
            context="Hotel Name: The Regal Crown. Verification status check.",
            system_instruction=SYSTEM_INSTRUCTIONS,
        )
    except (LLMConfigurationError, LLMValidationError, LLMProviderError) as exc:
        print(f"Smoke test failed: {exc}", file=sys.stderr)
        return 1

    print("Gemini Generation Smoke Test")
    print("============================")
    print(f"Provider: {provider.provider_name}")
    print(f"Model: {provider.model_name}")
    print(f"Response: {answer}")
    return 0


def _run_query(
    *,
    query: str,
    top_k: int | None,
    min_similarity: float | None,
) -> int:
    """Run semantic retrieval against PostgreSQL and generate a grounded answer."""
    settings = get_settings()
    session_factory = get_session_factory()
    try:
        with session_factory() as db:
            retrieval, generation = retrieve_and_generate(
                db,
                query=query,
                top_k=top_k,
                min_similarity=min_similarity,
                settings=settings,
            )
    except (
        EmbeddingConfigurationError,
        EmbeddingValidationError,
        EmbeddingProviderError,
        LLMConfigurationError,
        LLMValidationError,
        LLMProviderError,
    ) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print("NiwaraAI Phase 5 Contextual Generation")
    print("======================================")
    print(f"Query: {retrieval.query}")
    print(f"Embedding model: {retrieval.embedding_model}")
    print(f"Generation model: {generation.model}")
    print(f"Retrieval status: {retrieval.status}")
    print(f"Generation status: {generation.status}")
    print(f"Top-K: {retrieval.top_k} | Min similarity: {retrieval.min_similarity:.2f}")
    print()

    if retrieval.results:
        print("Retrieved Documents:")
        for index, item in enumerate(retrieval.results, start=1):
            print(
                f"  {index}. [{item.document_title}] "
                f"(doc_id={item.document_id}, chunk_id={item.chunk_id}, "
                f"cosine_distance={item.cosine_distance:.4f}, "
                f"similarity_score={item.similarity_score:.4f})"
            )
            print(f"     {item.content}")
    else:
        print("Retrieved Documents: None met the configured similarity threshold.")
        print("LLM Call: Skipped (no grounded context available).")

    print()
    print(f"Answer: {generation.answer}")
    print()
    if generation.sources:
        print("Source Documents:")
        for source in generation.sources:
            print(
                f"  - {source.document_title} "
                f"(document_id={source.document_id}, chunk_id={source.chunk_id}, "
                f"similarity_score={source.similarity_score:.4f})"
            )
    else:
        print("Source Documents: None")

    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Test Gemini contextual response generation over pgvector retrieval."
    )
    parser.add_argument(
        "--query",
        type=str,
        help="Guest question to retrieve knowledge for and answer using Gemini.",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=None,
        help="Optional override for number of retrieved chunks (1-10).",
    )
    parser.add_argument(
        "--min-similarity",
        type=float,
        default=None,
        help="Optional override for minimum cosine similarity threshold (0.0-1.0).",
    )
    parser.add_argument(
        "--smoke-test",
        action="store_true",
        help="Run a single Gemini generation connectivity check without querying PostgreSQL.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.smoke_test:
        return _run_smoke_test()

    if not args.query:
        parser.error("Provide --query \"...\" or pass --smoke-test.")

    return _run_query(
        query=args.query,
        top_k=args.top_k,
        min_similarity=args.min_similarity,
    )


if __name__ == "__main__":
    raise SystemExit(main())
