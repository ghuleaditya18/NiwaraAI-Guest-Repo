# Phase 3 – Implementation Report

**Date:** 9 December 2026  
**Project:** NiwaraAI Guest Interface (`niwara-guest-ui`)  
**Phase:** Phase 3 – Embeddings and `pgvector` (Completed with Google Gemini `gemini-embedding-2`)

---

## 1. Provider Switch Summary (OpenAI → Google Gemini)

- Initial live testing with OpenAI `text-embedding-3-small` returned HTTP `429 insufficient_quota` (`credit_balance_exhausted`).
- Installed the official `google-genai` Python SDK (`3.8.0`), implemented `GeminiEmbeddingProvider` (`backend/app/embeddings/gemini_provider.py`), and added `backend/app/embeddings/factory.py` so `EMBEDDING_PROVIDER=gemini` selects Gemini without requiring `OPENAI_API_KEY` (while preserving `OpenAIEmbeddingProvider`).
- Configured `EMBEDDING_PROVIDER=gemini`, `EMBEDDING_MODEL=gemini-embedding-2`, and `EMBEDDING_DIMENSIONS=1536` with `GEMINI_API_KEY` stored only in `backend/.env`.

---

## 2. Database & Vector Schema

- **PostgreSQL:** `PostgreSQL 18.7 on x86_64-windows`
- **`pgvector` Extension:** `1.0.0` enabled in `niwara_ai`
- **Alembic Head:** `0003_add_pgvector_embeddings`
- **Preserved Existing Data:** `1` hotel (`The Regal Crown`), `5` knowledge documents, `5` knowledge chunks (`id` 1–5) — no existing tables dropped or altered destructively.

---

## 3. Real Gemini Embedding & PostgreSQL Verification Results

1. **One-Record Smoke Test (`python -m app.embeddings.run --smoke-test`):**
   - `Provider: gemini`, `Model: gemini-embedding-2`, `Chunk ID: 1`
   - `Formatted input: title: Breakfast Timings | text: Breakfast is served from 7:00 AM to 10:00 AM.`
   - `Returned dimensions: 1536`
2. **Full Embedding Generation (`python -m app.embeddings.run`):**
   - `Total chunks: 5`
   - `Already embedded: 0`
   - `Successfully embedded: 5`
   - `Failed: 0`
   - `Skipped: 0`
   - `Embedding model: gemini-embedding-2`, `Dimensions: 1536`
3. **Idempotency Re-Run (`python -m app.embeddings.run`):**
   - `Total chunks: 5`, `Already embedded: 5`, `Successfully embedded: 0`, `Failed: 0`, `Skipped: 0`.
4. **PostgreSQL Storage Verification (`python -m app.embeddings.run --verify-only`):**
   - `Total chunks: 5`, `Chunks with embeddings: 5`
   - `Stored models: ['gemini-embedding-2']`, `Stored dimensions: [1536]`
   - Verified `len=1536`, non-null SHA-256 `content_hash`, and UTC `embedded_at` timestamp on all 5 chunks.
5. **Cosine-Distance Search Verification (`python -m app.embeddings.run --search "What time is breakfast?"`):**
   - Formatted query: `task: search result | query: What time is breakfast?`
   - Top match: `chunk_id=1` (`distance=0.165205`, `'Breakfast is served from 7:00 AM to 10:00 AM.'`).

---

## 4. Automated Test, Lint & Build Results

- **`pytest -v` (`backend/tests/`):** **33 / 33 passed** (`2.01s`) — includes mocked unit tests for Gemini & OpenAI providers, asymmetric formatting, auth/quota/timeout error handling, dimension validation, content hashing, and idempotency.
- **`npm run lint` (`eslint .`):** Passed (`exit code 0`).
- **`npm run build` (`vite build`):** Passed (`exit code 0`).

---

## 5. Files Created & Modified for Gemini Integration

### Created
- `backend/app/embeddings/gemini_provider.py`
- `backend/app/embeddings/factory.py`

### Modified
- `backend/requirements.txt` (added `google-genai>=1.0.0`)
- `backend/.env.example` & `backend/app/core/config.py` (added `GEMINI_API_KEY`, defaulted to `gemini` / `gemini-embedding-2` / `1536`)
- `backend/app/embeddings/__init__.py`
- `backend/app/embeddings/base.py` (added `format_document_for_embedding`, `format_query_for_embedding`)
- `backend/app/embeddings/openai_provider.py`
- `backend/app/embeddings/embedding_service.py`
- `backend/app/embeddings/run.py` (added `--smoke-test` and query formatting for `--search`)
- `backend/tests/test_embeddings.py`
- `backend/README.md`
- `Docs/practical-ai/phase3-embeddings-pgvector.md`
- `Docs/practical-ai/phase3-implementation-report.md`

---

## 6. Remaining Limitations & Readiness for Phase 4

- **Limitations:** Guest-facing chat (`POST /api/v1/assistant/chat`) still uses Phase 1 database keyword lookup (`database_keyword_lookup`); `pgvector` cosine-distance search is currently exposed only via the Phase 3 verification CLI (`--search`) and service helper.
- **Phase 4 Readiness:** **Ready.** All 5 hotel knowledge chunks are embedded with `gemini-embedding-2` (`1536` dimensions) in `niwara_ai` with asymmetric document/query formatting verified end-to-end.
