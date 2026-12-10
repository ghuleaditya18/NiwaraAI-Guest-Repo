"""CLI runner to process active knowledge documents into PostgreSQL chunks."""

import argparse
import sys

from app.core.database import DatabaseConnectionError, get_session_factory
from app.services.document_processing_service import (
    ProcessingSummary,
    process_knowledge_documents,
)


def format_processing_summary(summary: ProcessingSummary) -> str:
    """Render a clean human-readable document processing report."""
    lines = [
        "Document Processing Summary",
        "",
        f"Documents found: {summary.documents_found}",
        f"Documents processed: {summary.documents_processed}",
        f"Documents unchanged: {summary.documents_unchanged}",
        f"Documents skipped: {summary.documents_skipped}",
        f"Chunks created: {summary.chunks_created}",
        f"Chunks updated: {summary.chunks_updated}",
        f"Chunks deleted: {summary.chunks_deleted}",
        f"Total active chunks: {summary.total_active_chunks}",
        f"Errors: {summary.errors}",
    ]
    if summary.error_details:
        lines.append("")
        lines.append("Error Details:")
        for detail in summary.error_details:
            lines.append(f"- {detail}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Process active knowledge_documents records into knowledge_chunks."
    )
    parser.add_argument(
        "--document-id",
        type=int,
        default=None,
        help="Optional single KnowledgeDocument ID to process.",
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=None,
        help="Override configured CHUNK_SIZE for this run.",
    )
    parser.add_argument(
        "--chunk-overlap",
        type=int,
        default=None,
        help="Override configured CHUNK_OVERLAP for this run.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Reprocess documents even if content and chunk settings are unchanged.",
    )
    args = parser.parse_args(argv)

    try:
        session_factory = get_session_factory()
        with session_factory() as db:
            summary = process_knowledge_documents(
                db,
                document_id=args.document_id,
                chunk_size=args.chunk_size,
                chunk_overlap=args.chunk_overlap,
                force=args.force,
            )
    except (DatabaseConnectionError, ValueError) as exc:
        print(f"Document processing failed: {exc}", file=sys.stderr)
        return 1

    print(format_processing_summary(summary))
    return 1 if summary.errors > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
