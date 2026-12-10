# Phase 4 – Semantic Search and Retrieval

**Project:** NiwaraAI Guest Interface (`niwara-guest-ui`)  
**Phase:** Phase 4 – Semantic Search & PostgreSQL `pgvector` Retrieval (Pre-LLM Generation)

---

## 1. Semantic Search Fundamentals

Semantic search retrieves information based on **meaning and intent** rather than exact keyword overlap. Instead of requiring words like `"breakfast"` to appear verbatim in a query, both stored hotel chunks and incoming guest questions are converted into 1536-dimensional embedding vectors and compared geometrically in vector space.

For example, `"When can guests have their morning meal?"` shares no content keywords with `"Breakfast is served from 7:00 AM to 10:00 AM."`, yet Gemini Embedding 2 places both vectors close together (`similarity = 0.829761`).

---

## 2. Retrieval Architecture Diagram

```mermaid
flowchart TD
    A["Guest Query (POST /api/v1/knowledge/search or CLI)"] --> B["Validate & Normalise Whitespace"]
    B --> C{"Embedded Chunks Exist in PostgreSQL?"}
    C -- "No (0 chunks)" --> Z1["Return status: no_chunks_available (0 API calls)"]
    C -- "Yes" --> D["Format Query: task: search result | query: USER_QUESTION"]
    D --> E["Gemini Embedding 2 (1536-dim Query Vector)"]
    E --> F["Validate 1536 Finite Dimensions"]
    F --> G["PostgreSQL pgvector Query (<=> Cosine Distance)"]
    G --> H["Join knowledge_documents + Filter distance <= 1 - RETRIEVAL_MIN_SIMILARITY"]
    H --> I["Order by Cosine Distance ASC, Limit TOP_K"]
    I --> J{"Matches Found?"}
    J -- "Yes" --> K["Return matches_found with similarity_score & cosine_distance"]
    J -- "No" --> Z2["Return status: no_relevant_matches (No Hallucinated Answers)"]
```

---

## 3. Query Embedding Generation

Implemented in `generate_query_embedding()` (`backend/app/embeddings/embedding_service.py`):

1. Validates the query is non-empty and normalises redundant whitespace (`normalize_text`).
2. Formats the query using Gemini's asymmetric retrieval prefix (`format_query_for_embedding`):
   ```text
   task: search result | query: USER_QUESTION
   ```
3. Calls the configured `GeminiEmbeddingProvider` (`gemini-embedding-2`, `output_dimensionality=1536`).
4. Validates that exactly 1536 finite numeric components are returned.
5. Never exposes `GEMINI_API_KEY` or falls back to random vectors.

---

## 4. Cosine Distance and Similarity Score

PostgreSQL `pgvector` computes **cosine distance** (`<=>`):

$$\text{cosine\_distance}(A, B) = 1 - \frac{A \cdot B}{\|A\|\|B\|}$$

Our retrieval service (`backend/app/services/retrieval_service.py`) returns both metrics:

- **`cosine_distance`**: Lower is closer (`0.0` = identical direction).
- **`similarity_score`**: $1 - \text{cosine\_distance}$ (higher is more similar, `1.0` = identical).

All distance calculations, threshold filtering (`distance <= 1 - min_similarity`), ordering (`ORDER BY distance ASC`), and `LIMIT top_k` execute **directly inside PostgreSQL** without loading embeddings into Python memory.

---

## 5. Top-K Retrieval and Similarity Threshold

Configured via environment settings (`backend/app/core/config.py` / `backend/.env.example`):

- **`RETRIEVAL_TOP_K = 3`** (default `3`, allowed range `1..10`).
- **`RETRIEVAL_MIN_SIMILARITY = 0.72`** (allowed range `0.0..1.0`).

### Why `0.72` Was Selected (Empirical Calibration)

Testing all 10 evaluation questions against `niwara_ai` with `gemini-embedding-2` showed a clean separation:
- Supported direct and paraphrased FAQ queries (`Q1`–`Q4`, `Q6`) scored between **`0.7928` and `0.8764`**.
- Unsupported or out-of-scope queries (`Q5` internet password, `Q7` early check-in policy, `Q8` general facilities list, `Q9` general services directory, `Q10` helicopter rental price) scored between **`0.6278` and `0.7105`**.

Setting `RETRIEVAL_MIN_SIMILARITY=0.72` retains true semantic matches while filtering out unsupported questions cleanly (`status: "no_relevant_matches"`). If future hotel documents cover broader topics or softer phrasing (e.g., early check-in policies), `RETRIEVAL_MIN_SIMILARITY` can be adjusted in `backend/.env` without code changes.

---

## 6. Semantic Search API (`POST /api/v1/knowledge/search`)

### Request

```json
{
  "query": "When can guests have their morning meal?",
  "top_k": 3
}
```

### Actual Response (`niwara_ai` + `gemini-embedding-2`)

```json
{
  "query": "When can guests have their morning meal?",
  "embedding_model": "gemini-embedding-2",
  "status": "matches_found",
  "results": [
    {
      "document_id": 1,
      "document_title": "Breakfast Timings",
      "chunk_id": 1,
      "content": "Breakfast is served from 7:00 AM to 10:00 AM.",
      "cosine_distance": 0.170239,
      "similarity_score": 0.829761
    }
  ],
  "total_results": 1,
  "message": null
}
```

### Error & Edge-Case Handling

- Empty / whitespace query or `top_k` outside `1..10`: HTTP `422`
- Missing API key / missing `pgvector`: HTTP `503`
- Upstream Gemini auth error / invalid vector dims: HTTP `502`
- Gemini quota exhaustion / rate limit: HTTP `503`
- Gemini timeout: HTTP `504`
- Database failure: HTTP `503`
- `0` embedded chunks or `0` results above threshold: HTTP `200` with `total_results: 0` and explicit `status` (`no_chunks_available` or `no_relevant_matches`).

---

## 7. Real 10-Query Integration Test Results (`niwara_ai` + Gemini)

Executed against `POST /api/v1/knowledge/search` with `top_k=3` and `RETRIEVAL_MIN_SIMILARITY=0.72`:

| # | Question | Top Retrieved Document | Retrieved Content | Top Similarity | Retrieval Status | Outcome | Observation |
|---|---|---|---|---|---|---|---|
| 1 | `What time is breakfast served?` | `Breakfast Timings` | `Breakfast is served from 7:00 AM to 10:00 AM.` | `0.834562` | `matches_found` | **Pass** | Exact topic match ranked #1 (`total=1`). |
| 2 | `When can guests have their morning meal?` | `Breakfast Timings` | `Breakfast is served from 7:00 AM to 10:00 AM.` | `0.829761` | `matches_found` | **Pass** | Matched semantically without `"breakfast"` keyword. |
| 3 | `What are the breakfast timings?` | `Breakfast Timings` | `Breakfast is served from 7:00 AM to 10:00 AM.` | `0.876403` | `matches_found` | **Pass** | Highest similarity score (`dist=0.123597`). |
| 4 | `Tell me about the hotel Wi-Fi.` | `Wi-Fi Availability` | `Complimentary Wi-Fi is available in guest rooms.` | `0.792754` | `matches_found` | **Pass** | Retrieved Wi-Fi policy cleanly. |
| 5 | `What is the internet password?` | *None above 0.72* (`Wi-Fi Availability` was `0.688024`) | — | `0.688024` | `no_relevant_matches` | **Unsupported / Safe Filter** | Password is not in KB; safely filtered out rather than pretending to know password. |
| 6 | `What time is check-in?` | `Check-in Information` | `Standard check-in time begins at 2:00 PM.` | `0.810593` | `matches_found` (`total=2`) | **Pass** | Check-in #1 (`0.810593`), Check-out #2 (`0.734528`). |
| 7 | `Can I check into my room earlier?` | *None above 0.72* (`Check-in Information` was `0.710453`) | — | `0.710453` | `no_relevant_matches` | **Unsupported / Safe Filter** | Early check-in policy is not in KB; threshold rejected weak match. |
| 8 | `What facilities does the hotel provide?` | *None above 0.72* (`Wi-Fi Availability` was `0.689972`) | — | `0.689972` | `no_relevant_matches` | **Unsupported / Safe Filter** | No general facilities summary document exists in the 5-fact KB. |
| 9 | `Where can I find information about hotel services?` | *None above 0.72* (`Wi-Fi Availability` was `0.680362`) | — | `0.680362` | `no_relevant_matches` | **Unsupported / Safe Filter** | Meta-question has no matching KB document. |
| 10 | `What is the hotel's helicopter rental price?` | *None above 0.72* (`Check-out Information` was `0.627775`) | — | `0.627775` | `no_relevant_matches` | **Pass** | Completely unrelated query safely rejected (`0` results). |

---

## 8. CLI Verification

```powershell
cd backend
.\.venv\Scripts\python.exe -m app.embeddings.run --search "When can guests have their morning meal?"
```

Uses the exact same `semantic_search()` service as `POST /api/v1/knowledge/search`.

---

## 9. Known Limitations & Connection to Phase 5

- **Known Limitations:**
  - The knowledge base currently holds 5 short single-fact documents; broader questions (`"What facilities does the hotel provide?"`, early check-in, or Wi-Fi password) return `no_relevant_matches` because those facts are not stored.
  - `POST /api/v1/assistant/chat` still uses Phase 1 `database_keyword_lookup`; it is intentionally kept separate until Phase 5 integrates retrieved chunks + LLM generation.
- **Next Phase (Phase 5 – Grounded RAG Response Generation):**
  Phase 5 will pass the `RetrievalResultItem` chunks returned by `semantic_search()` as grounded context into an LLM prompt (with strict no-hallucination and safety rules) to generate natural guest-facing answers inside `POST /api/v1/assistant/chat`.
