# Phase 1 – Backend & PostgreSQL Setup Guide

**Project:** NiwaraAI Guest Interface (`niwara-guest-ui`)  
**Phase:** Phase 1 – Backend, PostgreSQL Database & Frontend Axios Integration

---

## 1. Backend Architecture

The backend separates HTTP routing, request/response validation, business orchestration, database models, and seed logic:

- **`app/core/config.py`**: Loads `DATABASE_URL`, `APP_NAME`, `APP_ENV`, and `CORS_ORIGINS` from `backend/.env` using `pydantic-settings`. Credentials are never hardcoded or exposed to React.
- **`app/core/database.py`**: Configures the SQLAlchemy `Engine`, `sessionmaker`, FastAPI `get_db` dependency, `check_database_health`, and `DatabaseConnectionError`.
- **`app/models/`**: SQLAlchemy ORM models (`Hotel`, `KnowledgeDocument`, `ServiceRequest`).
- **`app/schemas/`**: Pydantic v2 validation and serialization schemas.
- **`app/services/`**:
  - `knowledge_service.py`: Queries active hotel profile and knowledge records from PostgreSQL (supporting category filtering and Phase 1 deterministic keyword lookup).
  - `assistant_service.py`: Applies privacy rules, sensitive-action escalations, housekeeping confirmation checks, PostgreSQL knowledge lookup, and unknown-information fallback.
  - `service_request_service.py`: Validates explicit guest confirmation and stores service requests with status `PENDING_STAFF_REVIEW`.
- **`app/api/routes/`**: Versioned FastAPI endpoints under `/api/v1`.
- **`app/main.py`**: Configures CORS and global `DatabaseConnectionError` / `SQLAlchemyError` exception handlers returning HTTP `503`.

---

## 2. Database Configuration & Schema

- **Database Name:** `niwara_ai`
- **Connection String Format (`backend/.env`):**

```env
DATABASE_URL=postgresql+psycopg://username:password@localhost:5432/niwara_ai
```

### Tables Created by `0001_initial_schema.py`

1. **`hotels`**
   - `id` (PK), `name` (unique), `tagline`, `description`, `reception_hours`, `check_in_time`, `check_out_time`, `is_active`, `created_at`, `updated_at`
2. **`knowledge_documents`**
   - `id` (PK), `slug` (unique, indexed), `title`, `category` (indexed), `content`, `source`, `document_type`, `chunk_index`, `chunk_metadata` (JSON), `is_active` (indexed), `created_at`, `updated_at`
   - Designed so Phase 2 can extend this model with document ingestion, text chunking, and `pgvector` embeddings.
3. **`service_requests`**
   - `id` (PK), `reference_code` (unique), `session_id` (indexed), `request_type`, `item`, `quantity`, `description`, `status` (defaults to `PENDING_STAFF_REVIEW`), `guest_confirmed`, `created_at`, `updated_at`

---

## 3. Step-by-Step Setup Commands

### Step 1: Create PostgreSQL Database (if not already created)

```powershell
psql -U postgres -h localhost -c "CREATE DATABASE niwara_ai;"
```

*(Optionally create a dedicated least-privilege PostgreSQL user and grant privileges on `niwara_ai`.)*

### Step 2: Install Backend Dependencies & Configure `.env`

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit backend\.env with your PostgreSQL username and password
```

### Step 3: Run Alembic Migrations & Seed Data

```powershell
alembic upgrade head
python -m app.seed.hotel_data
```

### Step 4: Start the Backend API

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### Step 5: Configure & Start the Frontend

```powershell
cd ..
Copy-Item .env.example .env
npm install
npm run dev
```

### Step 6: Run Backend Tests

```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```
