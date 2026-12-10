# Backend API Reference (Phase 1)

**Base URL:** `http://127.0.0.1:8000/api/v1`  
**Frontend Client:** `src/services/api.js` (Axios, configured via `VITE_API_BASE_URL`)

---

## 1. `GET /api/v1/health`

Checks backend availability and executes `SELECT 1` against PostgreSQL.

- **200 OK:**
```json
{
  "status": "ok",
  "database": "connected"
}
```
- **503 Service Unavailable** (database unreachable or `DATABASE_URL` missing):
```json
{
  "detail": "Database connectivity check failed.",
  "error_code": "DATABASE_UNAVAILABLE"
}
```

---

## 2. `GET /api/v1/hotel`

Returns the active hotel profile from the `hotels` table.

- **200 OK:**
```json
{
  "id": 1,
  "name": "The Regal Crown",
  "tagline": "Your Guest Companion",
  "description": "Personal hotel guest assistance portal for stay information and concierge requests.",
  "reception_hours": "24/7",
  "check_in_time": "2:00 PM",
  "check_out_time": "11:00 AM",
  "is_active": true,
  "created_at": "2026-12-09T09:50:00Z",
  "updated_at": "2026-12-09T09:50:00Z"
}
```
- **404 Not Found:** Returned if no active hotel profile has been seeded.

---

## 3. `GET /api/v1/knowledge`

Returns active knowledge documents from `knowledge_documents`, optionally filtered by `category` (case-insensitive).

- **Query Parameters:** `category` (optional, e.g. `?category=Dining`)
- **200 OK:**
```json
{
  "items": [
    {
      "id": 1,
      "slug": "breakfast",
      "title": "Breakfast Timings",
      "category": "Dining",
      "content": "Breakfast is served from 7:00 AM to 10:00 AM.",
      "source": "hotel_operations_faq",
      "document_type": "faq",
      "chunk_index": 0,
      "chunk_metadata": {
        "section": "Dining",
        "keywords": ["breakfast", "morning meal", "dining", "eat"],
        "prompt_suggestion": "What time is breakfast?"
      },
      "is_active": true,
      "created_at": "2026-12-09T09:50:00Z",
      "updated_at": "2026-12-09T09:50:00Z"
    }
  ],
  "total": 1,
  "category": "Dining"
}
```

---

## 4. `GET /api/v1/knowledge/{document_id}`

Returns a single active knowledge document by primary key `id`.

- **200 OK:** Returns the `KnowledgeDocumentResponse` object.
- **404 Not Found:** Returned when no active document matches `document_id`.

---

## 5. `POST /api/v1/assistant/chat`

Processes a guest message through privacy checks, sensitive-action escalation rules, housekeeping confirmation checks, and PostgreSQL knowledge lookup (`database_keyword_lookup`).

- **Request Body:**
```json
{
  "message": "What time is breakfast?",
  "session_id": "guest-session-1"
}
```
- **200 OK (FAQ Match):**
```json
{
  "kind": "faq",
  "reply": "Breakfast is served from 7:00 AM to 10:00 AM.",
  "escalation_label": null,
  "supporting_documents": [
    {
      "id": 1,
      "slug": "breakfast",
      "title": "Breakfast Timings",
      "category": "Dining",
      "content": "Breakfast is served from 7:00 AM to 10:00 AM.",
      "source": "hotel_operations_faq"
    }
  ],
  "pending_action": null,
  "retrieval_mode": "database_keyword_lookup"
}
```
- **200 OK (Housekeeping Confirmation Required):**
  Returns `kind: "tool_confirmation"` and `pending_action` (`request_type`, `item`, `quantity`, `description`, `requires_confirmation: true`).
- **200 OK (Privacy / Escalation / Fallback):**
  Returns `kind: "privacy"`, `"escalation"`, or `"fallback"` with `supporting_documents: []`.
- **422 Unprocessable Entity:** Returned when `message` is missing or whitespace-only.

---

## 6. `POST /api/v1/service-requests`

Validates explicit guest confirmation and stores a service request in `service_requests` with status `PENDING_STAFF_REVIEW`.

- **Request Body:**
```json
{
  "session_id": "guest-session-1",
  "request_type": "housekeeping",
  "item": "Extra Towels",
  "quantity": 1,
  "description": "Guest requested 1 × Extra Towels.",
  "guest_confirmed": true
}
```
- **201 Created:**
```json
{
  "id": 1,
  "reference_code": "HK-8BB128",
  "session_id": "guest-session-1",
  "request_type": "housekeeping",
  "item": "Extra Towels",
  "quantity": 1,
  "description": "Guest requested 1 × Extra Towels.",
  "status": "PENDING_STAFF_REVIEW",
  "guest_confirmed": true,
  "message": "Your request (HK-8BB128) for 1 × Extra Towels has been recorded with status PENDING_STAFF_REVIEW. A staff member has not been notified automatically in this phase.",
  "created_at": "2026-12-09T09:56:31Z",
  "updated_at": "2026-12-09T09:56:31Z"
}
```
- **400 Bad Request:** Returned when `guest_confirmed` is `false` or `request_type` is unsupported.
- **422 Unprocessable Entity:** Returned when required fields are blank or `quantity` is outside `1..5`.

---

## 7. `POST /api/v1/knowledge/search`

Embeds the guest query using Gemini (`gemini-embedding-2`, `1536` dimensions) and performs Top-K cosine-distance retrieval against PostgreSQL `pgvector` `knowledge_chunks`.

- **Request Body:**
```json
{
  "query": "When can guests have their morning meal?",
  "top_k": 3
}
```
- **200 OK (`matches_found` / `no_relevant_matches` / `no_chunks_available`):**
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
- **422 Unprocessable Entity:** Blank/whitespace query or `top_k` outside `1..10`.
- **502 / 503 / 504:** Provider auth/dimension error (`502`), missing config/quota/`pgvector`/DB error (`503`), or upstream timeout (`504`).
