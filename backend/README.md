# NiwaraAI Guest Backend (Phase 1)

FastAPI + SQLAlchemy + Alembic + PostgreSQL backend for the NiwaraAI Guest Interface.

## Directory Structure

```text
backend/
  alembic/
    versions/
      0001_initial_schema.py
    env.py
    script.py.mako
  app/
    api/
      routes/
        assistant.py
        health.py
        hotel.py
        knowledge.py
        service_requests.py
    core/
      config.py
      database.py
    models/
      hotel.py
      knowledge_document.py
      service_request.py
    schemas/
      assistant.py
      hotel.py
      knowledge.py
      service_request.py
    seed/
      hotel_data.py
    ingestion/
      run.py
    embeddings/
      base.py
      embedding_service.py
      factory.py
      gemini_provider.py
      openai_provider.py
      run.py
    llm/
      __init__.py
      base.py
      gemini_provider.py
      generation_service.py
      prompt_templates.py
      run.py
    services/
      assistant_service.py
      document_processing_service.py
      knowledge_service.py
      retrieval_service.py
      service_request_service.py
    utils/
      chunking.py
    main.py
  tests/
    conftest.py
    test_api.py
    test_chunking_and_processing.py
    test_database_errors.py
    test_embeddings.py
    test_llm.py
    test_retrieval.py
  .env.example
  alembic.ini
  requirements.txt
```

## Setup & Run Commands

1. Create and activate the virtual environment:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Create `backend/.env` from `.env.example` and configure your PostgreSQL credentials:

```env
DATABASE_URL=postgresql+psycopg://postgres:your_password@localhost:5432/niwara_ai
APP_NAME=NiwaraAI Guest Backend
APP_ENV=development
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

3. Create the `niwara_ai` database in PostgreSQL (if it does not exist yet):

```sql
CREATE DATABASE niwara_ai;
```

4. Run Alembic migrations, seed representative hotel data, and process document chunks:

```powershell
alembic upgrade head
python -m app.seed.hotel_data
python -m app.ingestion.run
```

5. Check `pgvector` readiness and generate Gemini embeddings (`GEMINI_API_KEY` set in `backend/.env`):

```powershell
python -m app.embeddings.run --verify-only
python -m app.embeddings.run --smoke-test
python -m app.embeddings.run
python -m app.embeddings.run --search "When can guests have their morning meal?"
```

6. Verify Gemini grounded LLM generation via CLI (`Phase 5`):

```powershell
python -m app.llm.run --smoke-test
python -m app.llm.run --query "When can I have my morning meal?"
```

7. Start the FastAPI server:

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

8. Run backend tests:

```powershell
pytest -v
```
