"""Reusable text normalization and sentence-aware character chunking utilities."""

from dataclasses import dataclass
import re

DEFAULT_CHUNK_SIZE = 700
DEFAULT_CHUNK_OVERLAP = 100

_HORIZONTAL_WS_RE = re.compile(r"[ \t\f\v]+")
_LINE_TRIM_RE = re.compile(r"[ ]*\n[ ]*")
_EXCESS_NEWLINES_RE = re.compile(r"\n{3,}")
_SENTENCE_END_RE = re.compile(r"[.!?](?:\s|$)")


@dataclass(frozen=True)
class TextChunk:
    """Represents a single normalized chunk produced from a source document."""

    chunk_index: int
    content: str
    character_count: int


def normalize_text(text: str | None) -> str:
    """Normalize line endings and collapse redundant whitespace while keeping paragraphs."""
    if text is None:
        return ""
    cleaned = text.replace("\r\n", "\n").replace("\r", "\n")
    cleaned = _HORIZONTAL_WS_RE.sub(" ", cleaned)
    cleaned = _LINE_TRIM_RE.sub("\n", cleaned)
    cleaned = _EXCESS_NEWLINES_RE.sub("\n\n", cleaned)
    return cleaned.strip()


def validate_chunk_config(chunk_size: int, chunk_overlap: int) -> None:
    """Ensure chunking parameters produce bounded, forward-progressing chunks."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be a positive integer.")
    if chunk_overlap < 0:
        raise ValueError("chunk_overlap must be zero or a positive integer.")
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be strictly less than chunk_size.")


def _find_split_index(
    text: str,
    start: int,
    raw_end: int,
    min_split_offset: int,
) -> int:
    """Choose the best boundary in [start + min_split_offset, raw_end] for splitting."""
    window_start = min(raw_end, start + min_split_offset)

    paragraph_idx = text.rfind("\n\n", window_start, raw_end)
    if paragraph_idx != -1 and paragraph_idx > window_start:
        return paragraph_idx

    search_limit = min(raw_end + 1, len(text))
    sentence_matches = list(_SENTENCE_END_RE.finditer(text[window_start:search_limit]))
    if sentence_matches:
        candidate = window_start + sentence_matches[-1].start() + 1
        if window_start <= candidate <= raw_end:
            return candidate

    newline_idx = text.rfind("\n", window_start, raw_end)
    if newline_idx != -1 and newline_idx > window_start:
        return newline_idx

    space_idx = text.rfind(" ", window_start, raw_end)
    if space_idx != -1 and space_idx > window_start:
        return space_idx

    return raw_end


def _align_overlap_start(text: str, min_next_start: int, overlap_target: int, end: int) -> int:
    """Align overlap start to a clean word start without skipping characters."""
    pos = max(min_next_start, overlap_target)

    # If landing inside a word, walk backward to the word start so no partial word or gap occurs.
    while pos > min_next_start and pos < len(text) and not text[pos - 1].isspace() and not text[pos].isspace():
        pos -= 1

    # Skip leading whitespace at the chunk start.
    while pos < end and pos < len(text) and text[pos].isspace():
        pos += 1

    if pos >= end:
        pos = end
        while pos < len(text) and text[pos].isspace():
            pos += 1

    return max(min_next_start, pos)


def chunk_text(
    text: str | None,
    *,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[TextChunk]:
    """
    Split normalized text into sequential, overlapping chunks while preferring
    paragraph, sentence, line, and word boundaries.
    """
    validate_chunk_config(chunk_size, chunk_overlap)
    normalized = normalize_text(text)
    if not normalized:
        return []

    total_len = len(normalized)
    if total_len <= chunk_size:
        return [
            TextChunk(
                chunk_index=0,
                content=normalized,
                character_count=total_len,
            )
        ]

    min_split_offset = max(chunk_overlap + 1, int(chunk_size * 0.5))
    chunks: list[TextChunk] = []
    start = 0

    while start < total_len:
        while start < total_len and normalized[start].isspace():
            start += 1
        if start >= total_len:
            break

        raw_end = min(start + chunk_size, total_len)
        if raw_end >= total_len:
            end = total_len
        else:
            end = _find_split_index(normalized, start, raw_end, min_split_offset)
            if end <= start:
                end = raw_end

        chunk_content = normalized[start:end].strip()
        if chunk_content:
            chunks.append(
                TextChunk(
                    chunk_index=len(chunks),
                    content=chunk_content,
                    character_count=len(chunk_content),
                )
            )

        if end >= total_len:
            break

        overlap_target = end - chunk_overlap
        start = _align_overlap_start(normalized, start + 1, overlap_target, end)

    return chunks
