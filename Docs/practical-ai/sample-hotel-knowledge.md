# Representative Hotel Knowledge Dataset

**Property:** The Regal Crown  
**Seed Module:** `backend/app/seed/hotel_data.py`  
**Target Table:** `knowledge_documents` (and `hotels`)

---

## 1. Hotel Profile (`hotels` table)

| Field | Value |
|---|---|
| `name` | `The Regal Crown` |
| `tagline` | `Your Guest Companion` |
| `description` | `Personal hotel guest assistance portal for stay information and concierge requests.` |
| `reception_hours` | `24/7` |
| `check_in_time` | `2:00 PM` |
| `check_out_time` | `11:00 AM` |
| `is_active` | `true` |

---

## 2. Knowledge Records (`knowledge_documents` table)

Only verified facts provided for the property are seeded. Unverified topics (swimming pool, parking, pricing, room availability, cancellation rules, refund eligibility, restaurant hours) are intentionally excluded so the assistant falls back safely rather than guessing.

| # | `slug` | `title` | `category` | `content` | `source` | `document_type` | `chunk_index` |
|---|---|---|---|---|---|---|---|
| 1 | `breakfast` | `Breakfast Timings` | `Dining` | `Breakfast is served from 7:00 AM to 10:00 AM.` | `hotel_operations_faq` | `faq` | `0` |
| 2 | `checkin` | `Check-in Information` | `Arrival` | `Standard check-in time begins at 2:00 PM.` | `hotel_operations_faq` | `faq` | `0` |
| 3 | `checkout` | `Check-out Information` | `Departure` | `Standard check-out time is 11:00 AM.` | `hotel_operations_faq` | `faq` | `0` |
| 4 | `wifi` | `Wi-Fi Availability` | `Connectivity` | `Complimentary Wi-Fi is available in guest rooms.` | `hotel_operations_faq` | `faq` | `0` |
| 5 | `reception` | `Reception Availability` | `Front Desk` | `Reception is available 24/7 for guest assistance.` | `hotel_operations_faq` | `faq` | `0` |

---

## 3. Future RAG & Chunking Readiness

Each record already includes `source`, `document_type`, `chunk_index`, and `chunk_metadata` (JSON), allowing Phase 2 to support:

- Multi-document ingestion and text extraction from longer hotel policy PDFs/docs
- Splitting documents into indexed chunks (`chunk_index`)
- Storing vector embeddings in PostgreSQL with `pgvector` for top-K similarity retrieval
