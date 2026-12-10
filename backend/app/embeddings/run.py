"""CLI command to verify pgvector status and generate embeddings for knowledge chunks."""

import argparse
import sys
from sqlalchemy import select
from sqlalchemy.orm import joinedload

from app.core.config import get_settings
from app.core.database import DatabaseConnectionError, get_session_factory
from app.embeddings.base import (
    EmbeddingConfigurationError,
    EmbeddingProviderError,
    EmbeddingValidationError,
    PgvectorUnavailableError,
    format_document_for_embedding,
)
from app.embeddings.embedding_service import (
    EmbeddingGenerationSummary,
    check_pgvector_status,
    generate_embeddings_for_chunks,
    verify_vector_storage,
)
from app.embeddings.factory import create_embedding_provider
from app.models.knowledge_chunk import KnowledgeChunk
from app.models.knowledge_document import KnowledgeDocument
from app.services.retrieval_service import semantic_search


def format_embedding_summary(summary: EmbeddingGenerationSummary) -> str:
    """Format an embedding ingestion summary report."""
    lines = [
        "Embedding Generation Summary",
        "",
        f"Total chunks: {summary.total_chunks}",
        f"Already embedded: {summary.already_embedded}",
        f"Successfully embedded: {summary.successfully_embedded}",
        f"Failed: {summary.failed}",
        f"Skipped: {summary.skipped}",
        f"Embedding model: {summary.embedding_model}",
        f"Dimensions: {summary.dimensions}",
    ]
    if summary.errors:
        lines.append("")
        lines.append("Errors:")
        for err in summary.errors:
            lines.append(f"- {err}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate and store pgvector embeddings for active knowledge chunks."
    )
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="Check PostgreSQL version, pgvector readiness, and stored vector counts.",
    )
    parser.add_argument(
        "--smoke-test",
        action="store_true",
        help="Run a one-record real embedding smoke test against the first active chunk without writing to DB.",
    )
    parser.add_argument(
        "--search",
        type=str,
        default=None,
        help="Optional query text to verify semantic search using retrieval_service.",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=None,
        help="Optional Top-K limit for --search (1..10).",
    )
    parser.add_argument(
        "--min-similarity",
        type=float,
        default=None,
        help="Optional minimum similarity threshold for --search (0.0..1.0).",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=None,
        help="Override configured EMBEDDING_BATCH_SIZE.",
    )
    args = parser.parse_args(argv)

    settings = get_settings()
    batch_size = args.batch_size if args.batch_size is not None else settings.embedding_batch_size

    try:
        session_factory = get_session_factory()
        with session_factory() as db:
            pg_status = check_pgvector_status(db)
            if args.verify_only:
                print("PostgreSQL Vector Storage Check")
                print(f"Server version: {pg_status['server_version']}")
                print(f"pgvector available: {pg_status['extension_available']}")
                print(f"pgvector installed: {pg_status['extension_installed']}")
                print(f"pgvector version: {pg_status['extension_version']}")
                print(f"Embedding column present: {pg_status['embedding_column_present']}")
                if pg_status["embedding_column_present"]:
                    report = verify_vector_storage(db)
                    print(f"Total chunks: {report['total_chunks']}")
                    print(f"Chunks with embeddings: {report['embedded_chunks']}")
                    print(f"Stored models: {report['models']}")
                    print(f"Stored dimensions: {report['dimensions']}")
                    for rec in report["records"]:
                        print(
                            f"  chunk_id={rec['id']} doc_id={rec['document_id']} "
                            f"len={rec['actual_vector_length']} model={rec['embedding_model']} "
                            f"hash={rec['content_hash'][:12] if rec['content_hash'] else None} "
                            f"embedded_at={rec['embedded_at']}"
                        )
                return 0 if pg_status["extension_installed"] and pg_status["embedding_column_present"] else 1

            provider = create_embedding_provider(settings)

            if args.smoke_test:
                first_chunk = db.execute(
                    select(KnowledgeChunk)
                    .options(joinedload(KnowledgeChunk.document))
                    .join(KnowledgeDocument, KnowledgeChunk.document_id == KnowledgeDocument.id)
                    .where(KnowledgeDocument.is_active.is_(True))
                    .order_by(KnowledgeChunk.id.asc())
                ).scalars().first()
                if first_chunk is None:
                    print("No active knowledge chunks found for smoke test.", file=sys.stderr)
                    return 1
                doc_title = first_chunk.document.title if first_chunk.document else None
                formatted_text = format_document_for_embedding(doc_title, first_chunk.content)
                vector = provider.embed_text(formatted_text)
                print("Embedding Smoke Test Result")
                print(f"Provider: {provider.provider_name}")
                print(f"Model: {provider.model_name}")
                print(f"Chunk ID: {first_chunk.id}")
                print(f"Formatted input: {formatted_text}")
                print(f"Returned dimensions: {len(vector)}")
                print(f"Sample first 5 values: {[round(v, 6) for v in vector[:5]]}")
                return 0

            if args.search:
                retrieval = semantic_search(
                    db,
                    query=args.search,
                    top_k=args.top_k,
                    min_similarity=args.min_similarity,
                    provider=provider,
                    settings=settings,
                )
                print("Semantic Search Result")
                print(f"Query: {retrieval.query}")
                print(f"Embedding model: {retrieval.embedding_model}")
                print(f"Top-K: {retrieval.top_k} | Min similarity: {retrieval.min_similarity}")
                print(f"Retrieval status: {retrieval.status}")
                if retrieval.message:
                    print(f"Message: {retrieval.message}")
                if retrieval.results:
                    for idx, item in enumerate(retrieval.results, start=1):
                        print(
                            f"  {idx}. [{item.document_title}] (doc_id={item.document_id}, chunk_id={item.chunk_id}) "
                            f"distance={item.cosine_distance:.6f} similarity={item.similarity_score:.6f} "
                            f"content={item.content!r}"
                        )
                return 0

            summary = generate_embeddings_for_chunks(
                db,
                provider=provider,
                batch_size=batch_size,
                require_pgvector=True,
            )
    except (
        DatabaseConnectionError,
        EmbeddingConfigurationError,
        EmbeddingProviderError,
        EmbeddingValidationError,
        PgvectorUnavailableError,
        ValueError,
    ) as exc:
        print(f"Embedding execution blocked: {exc}", file=sys.stderr)
        return 1

    print(format_embedding_summary(summary))
    return 1 if summary.failed > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
