# Phase 3 – Embeddings and `pgvector` Guide

**Project:** NiwaraAI Guest Interface (`niwara-guest-ui`)  
**Phase:** Phase 3 – Embeddings & PostgreSQL `pgvector` Implementation

---

## 1. What Embeddings Are

An embedding is a fixed-length list of floating-point numbers (a dense numerical vector) produced by an AI model to represent the semantic meaning of text. Texts with similar meaning produce vectors that point in similar directions in vector space.

---

## 2. Why Embeddings Are Necessary for Semantic Search

Keyword lookup (Phase 1) requires exact words or predefined synonyms. If a guest asks *"Where can I get morning food?"* or *"What time do rooms open?"*, keyword matching can miss the intent. Embeddings capture semantic meaning so *"morning food"* maps close to *"Breakfast is served from 7:00 AM to 10:00 AM."*

---

## 3. Why We Switched from OpenAI to Google Gemini

We originally configured `text-embedding-3-small` (`OpenAIEmbeddingProvider`), which encountered HTTP `429 insufficient_quota` (`credit_balance_exhausted`) during live execution because the OpenAI account had no remaining billing credits. We retained the provider abstraction (`EmbeddingProvider`) and added `GeminiEmbeddingProvider` (`google-genai` SDK) using `GEMINI_API_KEY`, enabling real 1536-dimensional embedding generation via `gemini-embedding-2` without changing our PostgreSQL `VECTOR(1536)` schema.

---

## 4. Model, Dimensions, and Asymmetric Retrieval Format

- **Provider:** `gemini` (`GeminiEmbeddingProvider` via `google-genai`)
- **Model:** `gemini-embedding-2`
- **Output Dimensions:** `1536` (`output_dimensionality=1536`)
- **Environment Configuration (`backend/.env`):**
  ```env
  EMBEDDING_PROVIDER=gemini
  EMBEDDING_MODEL=gemini-embedding-2
  EMBEDDING_DIMENSIONS=1536
  GEMINI_API_KEY=<stored securely in backend/.env only>
  ```
- **Asymmetric Retrieval Formatting:**
  - Document chunks: `title: DOCUMENT_TITLE | text: DOCUMENT_CONTENT`
  - Future search queries: `task: search result | query: USER_QUESTION`

One embedding is generated per individual knowledge chunk; chunks are never merged into a single vector.

---

## 5. `pgvector` and PostgreSQL Vector Storage

- **PostgreSQL Version:** `PostgreSQL 18.7 on x86_64-windows, compiled by msvc-19.44.35229, 64-bit`
- **Extension:** `pgvector 1.0.0` (`SELECT extversion FROM pg_extension WHERE extname = 'vector';` → `1.0.0`)
- **`knowledge_chunks` Vector Columns (`0003_add_pgvector_embeddings`):**
  - `embedding`: `VECTOR(1536)`
  - `embedding_model`: `VARCHAR(100)` (`'gemini-embedding-2'`)
  - `embedding_dimensions`: `INTEGER` (`1536`)
  - `embedded_at`: `TIMESTAMPTZ`
  - `content_hash`: `VARCHAR(64)` (indexed SHA-256 of formatted chunk input)

---

## 6. How Content Hashes Prevent Unnecessary API Calls

Before calling the Gemini API, `embedding_service.py` computes `sha256(formatted_document_text)` and checks `chunk_needs_embedding()`:
- If `embedding` is non-null **and** `content_hash`, `embedding_model`, and `embedding_dimensions` match, the chunk is counted as `already_embedded` and skipped with **zero API calls**.
- If chunk content, document title, configured model, or dimensions change, the chunk is automatically re-embedded.

---

## 7. How Cosine Distance Works

Cosine distance measures angular distance between two vectors:

$$\text{cosine\_distance}(A, B) = 1 - \frac{A \cdot B}{\|A\|\|B\|}$$

Lower distance (`0.0` = identical direction) indicates higher semantic similarity. In SQLAlchemy + `pgvector`, `KnowledgeChunk.embedding.cosine_distance(query_vector)` translates to `<=>`.

---

## 8. Commands to Run

From `backend/`:

```powershell
# One-record real Gemini smoke test (no DB writes)
.\.venv\Scripts\python.exe -m app.embeddings.run --smoke-test

# Generate and store embeddings for all active chunks
.\.venv\Scripts\python.exe -m app.embeddings.run

# Verify PostgreSQL vector storage
.\.venv\Scripts\python.exe -m app.embeddings.run --verify-only

# Verify real cosine-distance search (Phase 3 verification CLI only)
.\.venv\Scripts\python.exe -m app.embeddings.run --search "What time is breakfast?"
```

---

## 9. Actual Database Verification & Cosine-Distance Results (`niwara_ai`)

- `python -m app.embeddings.run --verify-only`:
  - `pgvector version: 1.0.0`, `Embedding column present: True`
  - `Total chunks: 5`, `Chunks with embeddings: 5`
  - `Stored models: ['gemini-embedding-2']`, `Stored dimensions: [1536]`
  - Chunks 1–5 stored with `len=1536`, distinct SHA-256 `content_hash`, and `embedded_at=2026-12-09T17:58:45.670162+05:30`.
- Idempotent re-run (`python -m app.embeddings.run`):
  - `Total chunks: 5`, `Already embedded: 5`, `Successfully embedded: 0`, `Failed: 0`.
- Cosine-distance search (`task: search result | query: What time is breakfast?`):
  - Rank 1: `chunk_id=1` (`distance=0.165205`, `'Breakfast is served from 7:00 AM to 10:00 AM.'`)
  - Rank 2: `chunk_id=2` (`distance=0.327078`, `'Standard check-in time begins at 2:00 PM.'`)
  - Rank 3: `chunk_id=3` (`distance=0.334005`, `'Standard check-out time is 11:00 AM.'`)
  - Rank 4: `chunk_id=5` (`distance=0.335917`, `'Reception is available 24/7 for guest assistance.'`)
  - Rank 5: `chunk_id=4` (`distance=0.381668`, `'Complimentary Wi-Fi is available in guest rooms.'`)

---

## 10. Costs, Free-Tier Limitations & Security

- `GEMINI_API_KEY` is stored **only** in `backend/.env` and never exposed to React, logs, or API responses.
- Google Gemini API free-tier keys are subject to requests-per-minute (RPM) and tokens-per-minute (TPM) quotas; content-hash deduplication and explicit CLI execution (never on FastAPI startup) keep usage minimal.

---

## 11. Test Results

- **`pytest -v` (`backend/tests/`):** **33 / 33 passed** (mocked unit tests in `test_embeddings.py` verify Gemini/OpenAI provider selection, formatting, 1536-dim validation, auth/quota/timeout handling, hashing, and idempotency without calling paid APIs during unit tests).
- **Real API & PostgreSQL Verification:** Verified separately via `--smoke-test`, full `python -m app.embeddings.run`, `--verify-only`, idempotency re-run, and `--search`.

---

## 12. Next Phase: Semantic Search and Retrieval (Phase 4)

Phase 4 will wire semantic query embedding (`task: search result | query: ...`) and Top-K `pgvector` cosine-distance retrieval into the backend assistant service and API.
