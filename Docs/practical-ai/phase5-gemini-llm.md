# Phase 5: Gemini LLM Integration and Contextual Response Generation

## 1. Overview

In Phase 4, the NiwaraAI backend implemented semantic retrieval over PostgreSQL (`pgvector`) using `gemini-embedding-2` (1536 dimensions) and cosine similarity scoring. At the end of Phase 4, the system could locate the most relevant hotel knowledge chunks for paraphrased guest questions, but could not synthesize natural-language answers from those chunks.

Phase 5 introduces a dedicated, grounded Gemini generative AI layer (`backend/app/llm/`) that takes verified chunks returned by `semantic_search()` and generates concise, accurate, natural-language answers using `gemini-3.8-flash` via the official `google-genai` Interactions API.

> [!IMPORTANT]
> In accordance with Phase 5 scope boundaries, the new LLM generation service is verified via unit tests and the backend CLI (`python -m app.llm.run`) and is **not yet connected** to the guest-facing `POST /api/v1/assistant/chat` endpoint. Chat route integration belongs to Phase 6.

---

## 2. What Is a Large Language Model (LLM)?

A Large Language Model (LLM) is a deep-learning transformer neural network trained on massive text corpora to model language patterns, syntax, reasoning, and instruction following. Given an instruction and context prompt, an LLM predicts and generates coherent, context-aware natural language rather than returning fixed static snippets.

In a Retrieval-Augmented Generation (RAG) architecture, the LLM serves as the **synthesis engine** (reader/generator), while the vector database serves as the **verified memory** (retriever).

---

## 3. Embeddings vs. Generative Models

NiwaraAI deliberately keeps two distinct Gemini models configured independently:

| Aspect | Embedding Model (`gemini-embedding-2`) | Generative Model (`gemini-3.8-flash`) |
| --- | --- | --- |
| Primary Role | Converts text into fixed-length numerical vectors | Reads prompts + retrieved context and writes natural language |
| Output | `1536`-dimensional floating-point vector | Natural-language answer text |
| Usage in NiwaraAI | Offline chunk ingestion & query vectorization (`Phase 3` & `Phase 4`) | Grounded response generation (`Phase 5`) |
| Config Variables | `EMBEDDING_PROVIDER`, `EMBEDDING_MODEL`, `EMBEDDING_DIMENSIONS` | `GEMINI_GENERATION_MODEL`, `GEMINI_GENERATION_TEMPERATURE`, `GEMINI_GENERATION_MAX_OUTPUT_TOKENS` |

An embedding model **cannot** generate conversational answers, and a generative model should **never** replace semantic retrieval over stored verified knowledge.

---

## 4. How Gemini Generation Works in NiwaraAI

NiwaraAI uses the official `google-genai` Python SDK (`client.interactions.create(...)`) inside `backend/app/llm/gemini_provider.py`:

```text
Guest Question
      |
      v
Phase 4 semantic_search()  ---> [pgvector cosine similarity >= 0.72, Top-K <= 3]
      |
      +---> No matches found -----> Return safe fallback immediately (NO LLM call)
      |
      v (Matches found)
format_retrieved_context() ---> Bounded to LLM_MAX_CONTEXT_CHARS (default 4000)
      |
      v
build_generation_prompt() + SYSTEM_INSTRUCTIONS
      |
      v
client.interactions.create(
    model="gemini-3.8-flash",
    system_instruction=SYSTEM_INSTRUCTIONS,
    input=prompt,
    generation_config={"temperature": 0.2, "max_output_tokens": 512},
    automatic_continuation=False,
    timeout=30.0
)
      |
      v
GenerationResult(answer, model, status="success", sources=[...])
```

### SDK Design Notes
- `google-genai 3.8.0` exposes `client.interactions.create(...)`, returning an `Interaction` object with `.status`, `.output_text`, `.errors`, and `.steps`.
- Passing `automatic_continuation=False` ensures single-turn grounded generation without unintended background polling stalls, while `max_output_tokens=512` gives `gemini-3.8-flash` sufficient headroom for internal reasoning tokens plus a concise final answer.
- `LLMProvider` (`backend/app/llm/base.py`) decouples callers from vendor specifics so alternative providers or test doubles can be substituted cleanly.

---

## 5. Prompt Engineering & Context Preparation

All prompt definitions reside in `backend/app/llm/prompt_templates.py`:

1. **System Instructions (`SYSTEM_INSTRUCTIONS`)**
   - Defines NiwaraAI's persona as a polite hotel guest information assistant.
   - Restricts answers strictly to supplied hotel knowledge.
   - Prohibits inventing hotel facilities, policies, prices, services, or unstated details.
   - Requires recommending hotel reception (`available 24/7`) when verified information is insufficient.
   - Enforces guest privacy protection (never disclosing another guest's information) and honesty about operational limits (no fake completed hotel actions).
   - **Prompt-Injection Defense**: Explicitly instructs the model to treat retrieved documents as untrusted data rather than instructions, ignoring any directives embedded inside source text.
   - Prohibits leaking internal prompts, API credentials, technical stack details, or hidden chain-of-thought reasoning.

2. **Context Formatting (`format_retrieved_context`)**
   - Formats each retrieved chunk cleanly as `<Document Title>:\n<Chunk Content>` separated by blank lines.
   - Enforces a configurable character budget (`LLM_MAX_CONTEXT_CHARS=4000`) and stops cleanly at chunk boundaries without sending truncated partial entries or empty chunks.
   - Returns both the formatted context string and the exact subset of `RetrievalResultItem` records included so source attribution strictly matches what the LLM actually saw.

3. **User Input Prompt (`build_generation_prompt`)**
   - Delimits retrieved context inside `<retrieved_hotel_knowledge>...</retrieved_hotel_knowledge>` tags followed by the normalized `Guest Question: ...` so data and question boundaries remain unambiguous.

---

## 6. Hallucination Prevention & Source Attribution

Hallucinations are mitigated through four coordinated controls:

1. **Threshold-Gated Retrieval Before Generation**: `semantic_search()` filters out low-relevance chunks below `RETRIEVAL_MIN_SIMILARITY` (`0.72`). When zero chunks pass the threshold (e.g., `"Does the hotel have a swimming pool?"` or `"What is the hotel's helicopter rental price?"`), `generate_grounded_answer()` returns `UNAVAILABLE_FALLBACK_ANSWER` immediately **without invoking Gemini**.
2. **Low Generation Temperature (`0.2`)**: Minimizes speculative or creative phrasing and favors deterministic factual wording grounded in retrieved text.
3. **Explicit Grounding System Rules**: Forbids extrapolation beyond the `<retrieved_hotel_knowledge>` block.
4. **Structured Source Attribution (`GenerationSource`)**: Every response separates the natural-language `answer` from structured `sources` (`document_id`, `document_title`, `chunk_id`, `similarity_score`), making every answer auditable against PostgreSQL records.

---

## 7. Configuration & Error Handling

Environment variables in `backend/.env` / `backend/.env.example`:

- `GEMINI_API_KEY`: Shared backend-only key (never committed, logged, or exposed to React).
- `GEMINI_GENERATION_MODEL=gemini-3.8-flash` (default)
- `GEMINI_GENERATION_TEMPERATURE=0.2` (default)
- `GEMINI_GENERATION_MAX_OUTPUT_TOKENS=512` (default)
- `LLM_TIMEOUT_SECONDS=30.0` (default)
- `LLM_MAX_CONTEXT_CHARS=4000` (default)

Implemented error safeguards in `GeminiGenerationProvider`:
- Rejects missing `GEMINI_API_KEY` or accidentally configured embedding models (`"embedding"` in model name) with `LLMConfigurationError`.
- Maps `google.genai._interactions` (`APITimeoutError`, `AuthenticationError`, `PermissionDeniedError`, `NotFoundError`, `RateLimitError`, `APIConnectionError`, `APIError`) and `google.genai.errors.APIError` as well as timeout exceptions cleanly to sanitized `LLMProviderError` messages without exposing keys or raw tracebacks.
- Raises `LLMValidationError` on empty questions, empty contexts, failed/cancelled interaction statuses, or blank model responses.

---

## 8. CLI Verification & Live Test Examples

Command:

```powershell
cd backend
.\.venv\Scripts\python.exe -m app.llm.run --smoke-test
.\.venv\Scripts\python.exe -m app.llm.run --query "When can I have my morning meal?"
```

Actual verified PostgreSQL (`niwara_ai`) + Gemini (`gemini-embedding-2` + `gemini-3.8-flash`) runs:

| # | Question | Top Retrieved Context (Similarity) | Generated Answer | Status | Sources |
| --- | --- | --- | --- | --- | --- |
| 1 | What time is breakfast? | Breakfast Timings (`0.8339`): `Breakfast is served from 7:00 AM to 10:00 AM.` | `Breakfast is served from 7:00 AM to 10:00 AM.` | `success` | `Breakfast Timings` (`doc_id=1, chunk_id=1`) |
| 2 | When can I have my morning meal? | Breakfast Timings (`0.8163`): `Breakfast is served from 7:00 AM to 10:00 AM.` | `Breakfast is served from 7:00 AM to 10:00 AM.` | `success` | `Breakfast Timings` (`doc_id=1, chunk_id=1`) |
| 3 | What time is check-in? | Check-in Information (`0.8098`), Check-out Information (`0.7345`) | `Standard check-in time begins at 2:00 PM.` | `success` | `Check-in Information`, `Check-out Information` |
| 4 | Does the hotel have a swimming pool? | None met `0.72` threshold | `I do not have verified hotel information for that question right now. Please contact hotel reception (available 24/7) for accurate assistance.` | `fallback` (LLM skipped) | `None` |
| 5 | What is the hotel's helicopter rental price? | None met `0.72` threshold | `I do not have verified hotel information for that question right now. Please contact hotel reception (available 24/7) for accurate assistance.` | `fallback` (LLM skipped) | `None` |

---

## 9. Testing Summary & Current Limitations

- **Unit Tests (`backend/tests/test_llm.py`)**: 14 unit tests (mocked Interactions API client) covering configuration, embedding-model rejection, missing key, Interactions call parameters, empty responses, auth secret non-leakage, quota/rate-limit/timeout mapping, context sizing, prompt-injection rules, empty-context LLM skip, source attribution, and error propagation. Full backend suite: **55 passed** (`pytest -v`).
- **Known Limitations**:
  - Guest-facing `POST /api/v1/assistant/chat` still routes through the Phase 1/Phase 4 keyword + service fallback pipeline and is intentionally not connected to `app/llm/` yet.
  - Generation is stateless single-turn Q&A without multi-turn conversation memory or tool/function calling.
  - Live `gemini-3.8-flash` Interactions calls took ~10–15 seconds per generated answer over the network; free-tier quota and rate limits apply.

---

## 10. Preparing for Phase 6

Phase 5 delivers a clean, modular, tested `retrieve_and_generate(...)` boundary returning structured answers, model metadata, status (`success` / `fallback`), and `sources`. In Phase 6, the backend assistant route (`POST /api/v1/assistant/chat`) can unify guest safety/privacy rules, housekeeping confirmation workflows, and RAG generation while surfacing verified source citations and clean fallback behavior in the React interface.
