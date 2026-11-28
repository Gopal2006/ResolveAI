# ResolveAI Backend & AI/RAG Service

FastAPI modular monolith for ResolveAI's authentication, case management, Supabase Storage integration, document extraction/OCR, Indian legal knowledge base, hybrid RAG retrieval, Groq LLM inference, deterministic citation validation, and Redis-backed async workers.

## Local Setup

1. Ensure PostgreSQL (with `pgvector` extension), Redis, and Tesseract OCR are installed and running (or configured via managed services such as Supabase Postgres + Redis).
2. Create a Python 3.11+ virtual environment and install dependencies:
   ```bash
   cd backend
   uv venv
   uv pip install -e ".[dev]"
   ```
3. Configure `.env` in the repository root (copy from `.env.example`) with your `GROQ_API_KEY`, `JWT_SECRET`, `DATABASE_URL`, `REDIS_URL`, and Supabase Storage S3 credentials.
4. Run migrations and seed the curated Indian consumer-law corpus:
   ```bash
   alembic upgrade head
   python -m app.knowledge.seed_india_law
   ```
5. Start the API server and `arq` Redis worker:
   ```bash
   uvicorn app.main:app --reload --port 8000
   arq app.jobs.settings.WorkerSettings
   ```

## Testing & Quality Checks

```bash
pytest tests/ -v --tb=short
ruff check app/ tests/
mypy app/
```
