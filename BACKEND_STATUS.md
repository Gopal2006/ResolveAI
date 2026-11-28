# ResolveAI — Backend Status

**Last updated:** 2026-11-28  
**Branch:** `feature/backend-ai`  
**Owner:** Backend & AI Engineer

---

## Completed Modules

- **Foundation & Infrastructure (`backend/`):**
  - FastAPI application factory (`app/main.py`), Pydantic v2 `Settings`, request ID propagation (`X-Request-Id`), structured JSON logging with email/token/secret redaction, and standard error envelope (`{ error: { code, message, request_id, details } }`).
- **Database Schema & Migrations (`app/models/`, `alembic/`):**
  - Full relational + vector schema (`users`, `consents`, `cases`, `documents`, `document_versions`, `document_pages`, `document_chunks`, `extracted_facts`, `fact_revisions`, `case_events`, `evidence_links`, `legal_sources`, `legal_source_versions`, `legal_source_chunks`, `analysis_runs`, `findings`, `legal_citations`, `analysis_retrievals`, `drafts`, `export_jobs`, `processing_jobs`, `audit_events`).
  - Initial Alembic migration `0001_initial_schema` with `pgvector` extension and GIN full-text search indexes.
- **Authentication & Security (`app/security/`, `app/api/auth.py`):**
  - `bcrypt` password hashing (cost 12).
  - HS256 JWT tokens (`PyJWT`) issued on `/auth/register` and `/auth/login`.
  - Dual transport: sets `HttpOnly`, `SameSite=Lax` cookie (`resolveai_access_token`) for seamless `credentials: "include"` frontend compatibility **and** returns `access_token` (`token_type: "bearer"`) for Bearer clients.
  - Redis-backed `jti` revocation blocklist on `POST /auth/logout` and Redis sliding-window rate limiting.
  - Strict case ownership check (`verify_case_ownership`) returning `404 CASE_NOT_FOUND` for missing or foreign cases.
- **Storage & Document Processing (`app/storage/`, `app/document_processing/`):**
  - Supabase Storage Free Tier S3-compatible provider (`boto3` SigV4 + path-style presigned `PUT`/`GET` URLs), plus local filesystem test storage.
  - Magic-byte inspection, executable/macro rejection, SHA-256 duplicate detection, PyMuPDF PDF extraction, Tesseract OCR fallback, `python-docx` DOCX parser, TXT & EML parser, and structure-aware chunking.
- **Facts, Timeline & Legal Knowledge Base (`app/services/`, `app/knowledge/`):**
  - Immutable `raw_value` + `FactRevision` audit trail on `PATCH /facts/{id}`.
  - Chronological timeline with conflict flagging (`has_conflict`) across key dates.
  - Curated India consumer-protection knowledge base seeder (`IN-CPA-2019`, `IN-CP-JURISDICTION-RULES-2021`, `IN-ECOMMERCE-RULES-2020`, `IN-ECOMMERCE-AMENDMENT-2021`, `IN-ECOMMERCE-AMENDMENT-2026` marked `upcoming` effective `2027-01-01`, and `IN-NCH-CCPA-GUIDANCE`).
- **AI, Hybrid RAG, Citation Validation & Drafting (`app/ai/`, `app/jobs/`):**
  - Provider-neutral `LLMProvider` and `EmbeddingProvider` interfaces; centralized `GroqLLMProvider` with model capability registry, bounded retries, timeout handling, and token/latency tracking; Sentence Transformers (`all-MiniLM-L6-v2`, 384d).
  - Hybrid pgvector + PostgreSQL FTS retrieval with Reciprocal Rank Fusion, source diversity reranking, strict case isolation, and effective-date filtering.
  - Deterministic post-generation `CitationValidator` stripping unretrieved/fabricated/non-effective citations and downgrading unsupported claims.
  - Grounded complaint draft generator, export artifact builder, and `arq` Redis background worker (`run_document_extraction`, `run_case_analysis`, `run_export_generation`, `run_document_deletion`, `run_case_deletion`).

---

## Available API Endpoints (`/api/v1`)

| Group | Endpoints | Status |
|---|---|---|
| Health | `GET /health` | Implemented |
| Auth | `POST /auth/register`, `POST /auth/login`, `POST /auth/logout`, `GET /auth/me` | Implemented |
| Cases | `GET /cases`, `POST /cases`, `GET /cases/{id}`, `PATCH /cases/{id}`, `DELETE /cases/{id}` | Implemented |
| Documents | `POST /cases/{id}/documents/upload-intents`, `POST /cases/{id}/documents/{doc_id}/complete`, `GET /cases/{id}/documents`, `GET /cases/{id}/documents/{doc_id}`, `DELETE /cases/{id}/documents/{doc_id}` | Implemented |
| Facts | `GET /cases/{id}/facts`, `PATCH /cases/{id}/facts/{fact_id}` | Implemented |
| Timeline | `GET /cases/{id}/timeline`, `POST /cases/{id}/events`, `PATCH /cases/{id}/events/{event_id}` | Implemented |
| Analyses | `POST /cases/{id}/analyses`, `GET /cases/{id}/analyses/{analysis_id}`, `GET /cases/{id}/analyses/{analysis_id}/citations/{citation_id}` | Implemented |
| Drafts | `GET /cases/{id}/drafts`, `POST /cases/{id}/drafts`, `PATCH /cases/{id}/drafts/{draft_id}` | Implemented |
| Exports | `POST /cases/{id}/exports`, `GET /cases/{id}/exports/{export_id}` | Implemented |
| Legal Sources | `GET /legal-sources`, `GET /legal-sources/{source_id}` | Implemented |

---

## Frontend Integration Notes

1. **Auth compatibility:** No frontend changes required — `credentials: "include"` works out of the box with the `HttpOnly` JWT cookie, and `access_token` is also returned in `/auth/login` and `/auth/register` responses if Bearer headers are preferred later.
2. **Location shape:** Backend accepts both `{ location: { state, city } }` and flat `{ location_state, location_city }` and always returns `location: { state, city } | null`.
3. **Environment setup:** Populate `STORAGE_ACCESS_KEY_ID`, `STORAGE_SECRET_ACCESS_KEY`, `STORAGE_ENDPOINT`, `JWT_SECRET`, and `GROQ_API_KEY` in `.env` before connecting to live Supabase Storage and Groq. Ensure the `arq` worker (`arq app.jobs.settings.WorkerSettings`) is running alongside Uvicorn for asynchronous extraction, analysis, exports, and deletion jobs.
4. **Known limitations:**
   - Curated Indian legal sources represent structured snapshots from `docs/DOMAIN_SOURCES.md` and require qualified legal review and periodic re-verification against India Code / Gazette PDFs before production launch.
   - Automated tests verify API contracts, ownership isolation, extraction, RAG filtering, and citation validation using test fakes (`fakeredis`, SQLite, local storage, fake LLM/embeddings); live PostgreSQL + pgvector + Redis + Groq integration should also be verified against your configured PostgreSQL, Redis, Supabase Storage, and `.env` credentials.
