# Phase 2 – Document Processing and Text Chunking

**Project:** NiwaraAI Guest Interface (`niwara-guest-ui`)  
**Phase:** Phase 2 – Document Preparation & Text Chunking (Pre-Embeddings / Pre-pgvector)

---

## 1. What Document Processing Means

Document processing is the pipeline that reads raw knowledge records (or uploaded policies/manuals), validates that usable text exists, standardises formatting (normalising line endings and collapsing redundant whitespace), splits long passages into structured segments, attaches source metadata, and persists those segments cleanly in the database.

---

## 2. Why RAG Systems Need Document Preparation

Large Language Models (LLMs) and embedding models operate over bounded context windows and perform best when retrieved passages are focused and cleanly formatted:

- Dirty whitespace, inconsistent line endings, or empty draft records add noise to embeddings and waste tokens.
- Storing raw multi-page documents as a single unchunked blob makes retrieval coarse—returning either everything or nothing.
- Separating **source documents** (`knowledge_documents`) from **processed chunks** (`knowledge_chunks`) lets the system update or re-chunk documents cleanly without losing provenance.

---

## 3. What Text Chunking Means

Text chunking is the process of dividing a normalised text document into smaller, sequential segments (**chunks**) bounded by a maximum size (`CHUNK_SIZE`), while optionally repeating a short trailing window (`CHUNK_OVERLAP`) between neighbouring chunks.

---

## 4. Why Documents Are Divided Into Chunks

- **Embedding Model Limits:** Embedding models have maximum token/character limits per input vector.
- **Retrieval Precision:** Smaller, focused chunks allow vector search to match the exact paragraph answering a guest's question (e.g., check-in hours) rather than diluting the vector across an entire hotel handbook.
- **Prompt Budget Control:** Injecting only the top-K relevant chunks keeps LLM prompt length, latency, and API cost low.

---

## 5. Chunk Size and Chunk Overlap

Our implementation reads configurable defaults from `backend/app/core/config.py` (backed by `backend/.env`):

- **`CHUNK_SIZE = 700` characters** (default): Large enough to hold complete multi-sentence policy explanations, yet compact enough for focused embeddings.
- **`CHUNK_OVERLAP = 100` characters** (default): Repeats the tail of chunk `n` at the start of chunk `n + 1` (aligned to a word start so words are never sliced or skipped).

### Why Size and Overlap Matter for Future Semantic Retrieval

If a sentence bridges two adjacent chunks (for example, a condition in sentence 3 and an exception in sentence 4), splitting with zero overlap can separate the condition from its exception. An overlap of ~100 characters preserves cross-boundary context so semantic search in Phase 3 retrieves complete meaning without losing context at chunk edges.

---

## 6. How Our Implementation Works

1. **Normalisation & Chunking (`backend/app/utils/chunking.py`):**
   - `normalize_text()` converts `\r\n`/`\r` to `\n`, collapses redundant horizontal spaces, trims lines, and collapses 3+ blank lines to `\n\n`.
   - `chunk_text()` returns `[]` for empty/whitespace inputs, returns a single `TextChunk(chunk_index=0)` when `len(normalized) <= chunk_size`, and for longer text selects the best split boundary in priority order:
     1. Paragraph break (`\n\n`)
     2. Sentence boundary (`.`, `!`, `?` followed by whitespace or end of text)
     3. Line break (`\n`)
     4. Word space (` `)
     5. Hard character boundary (`raw_end`) as a last resort
   - Maintains sequential `chunk_index` (`0, 1, 2, ...`) and aligns overlap starts cleanly to word boundaries with zero lost characters.
2. **Processing Service (`backend/app/services/document_processing_service.py`):**
   - `process_knowledge_documents()` loads active `KnowledgeDocument` rows from PostgreSQL, normalises content, skips empty drafts (clearing stale chunks if needed), hashes normalised content (SHA-256) in chunk metadata, checks if existing chunks already match `(chunk_index, content, character_count, source_content_hash, chunk_size, chunk_overlap)`, and performs in-place updates / inserts / surplus deletions inside a transaction.
   - Re-running on unchanged documents creates **zero duplicate rows**.
3. **Ingestion CLI (`backend/app/ingestion/run.py`):**
   - Connects to PostgreSQL and prints a structured `Document Processing Summary`.
4. **Administrative API (`POST /api/v1/knowledge/process`):**
   - Triggers `process_knowledge_documents()` for local development use, guarded by a non-blocking `threading.Lock` (`409 Conflict` on concurrent runs) and explicitly documented as an unauthenticated local-dev endpoint (not exposed in the guest React UI).

---

## 7. Database Schema

Added table `knowledge_chunks` via Alembic migration `0002_add_knowledge_chunks.py` (`backend/app/models/knowledge_chunk.py`):

| Column | Type | Constraints / Notes |
|---|---|---|
| `id` | `Integer` | Primary key, indexed |
| `document_id` | `Integer` | Foreign key → `knowledge_documents.id` (`ON DELETE CASCADE`), indexed |
| `chunk_index` | `Integer` | Non-null, sequential (`0, 1, ...`); unique with `document_id` (`uq_knowledge_chunks_document_chunk_idx`) |
| `content` | `Text` | Non-null normalised chunk text |
| `character_count` | `Integer` | Non-null `len(content)` |
| `metadata` | `JSON` | Nullable; stores `document_slug`, `document_title`, `category`, `source`, `document_type`, `chunk_index`, `chunk_count`, `chunk_size`, `chunk_overlap`, `source_content_hash` |
| `created_at` | `DateTime(timezone=True)` | Server default `now()` |
| `updated_at` | `DateTime(timezone=True)` | Server default `now()`, auto-updated |

---

## 8. How to Run the Ingestion Command

From `backend/`:

```powershell
# Apply Phase 2 migration
.\.venv\Scripts\alembic.exe upgrade head

# Run document processing against PostgreSQL
.\.venv\Scripts\python.exe -m app.ingestion.run
```

Optional flags: `--document-id <id>`, `--chunk-size <n>`, `--chunk-overlap <n>`, `--force`.

---

## 9. Example Input and Generated Output

### Actual Seeded Input (`knowledge_documents`, `slug="breakfast"`)

- `id`: `1`
- `title`: `"Breakfast Timings"`
- `category`: `"Dining"`
- `content`: `"Breakfast is served from 7:00 AM to 10:00 AM."`

### Actual Stored Output (`knowledge_chunks`, `id=1`)

- `document_id`: `1`
- `chunk_index`: `0`
- `character_count`: `45`
- `content`: `"Breakfast is served from 7:00 AM to 10:00 AM."`
- `metadata`: includes `document_slug: "breakfast"`, `category: "Dining"`, `chunk_size: 700`, `chunk_overlap: 100`, and SHA-256 `source_content_hash`.

### Actual CLI Output on Live PostgreSQL (`niwara_ai`)

First run:
```text
Document Processing Summary

Documents found: 5
Documents processed: 5
Documents unchanged: 0
Documents skipped: 0
Chunks created: 5
Chunks updated: 0
Chunks deleted: 0
Total active chunks: 5
Errors: 0
```

Second run (idempotency check):
```text
Document Processing Summary

Documents found: 5
Documents processed: 0
Documents unchanged: 5
Documents skipped: 0
Chunks created: 0
Chunks updated: 0
Chunks deleted: 0
Total active chunks: 5
Errors: 0
```

---

## 10. Testing Results

Executed `.\.venv\Scripts\python.exe -m pytest -v` in `backend/`: **23 / 23 tests passed** (`0` failed), covering all 13 Phase 1 tests plus 10 new Phase 2 tests in `backend/tests/test_chunking_and_processing.py` (empty documents, short documents, long documents, sentence boundary splitting, chunk overlap, sequential indexes, invalid config validation, DB relationship + empty-doc skip, idempotent reprocessing, updating/shrinking document chunks, and `POST /api/v1/knowledge/process` + `409 Conflict` guard).

---

## 11. Current Limitations

- Only the 5 short FAQ records are currently seeded in `niwara_ai` (`5` chunks total, `1` chunk per document); multi-chunk behaviour is verified via automated unit/integration tests on fixture documents.
- `POST /api/v1/knowledge/process` has no authentication yet and is intended for local development only.
- No embeddings, `pgvector` extension, vector similarity search, or LLM generation exist in Phase 2.

---

## 12. How This Prepares the System for Embeddings (Phase 3)

In Phase 3, each row in `knowledge_chunks` provides clean, deduplicated, size-bounded `content` and source `metadata` ready to pass directly to an embedding model and store in a `pgvector` vector column (or linked embedding table) keyed by `knowledge_chunks.id` for Top-K semantic retrieval.
