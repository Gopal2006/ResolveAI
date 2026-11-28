# System Architecture

## 1. Architecture goals

ResolveAI's architecture must support private evidence handling, auditable extraction, grounded retrieval, versioned legal sources, and safe generation. It should be simple enough for a small team to build and operate.

### Design decisions

- Start as a **modular monolith** with background workers. Do not introduce microservices until a measured operational or scaling need exists.
- Store original uploads separately from derived text, embeddings, and generated artefacts.
- Treat a user's documents and public legal sources as different trust domains.
- Keep LLMs behind interfaces. The domain layer must not depend on one model vendor.
- Store provenance for every extraction, retrieval result, and analysis run.
- Use deterministic validation around model output. Do not rely on prompting alone for security or correctness.

## 2. Logical components

```text
[Browser / Mobile Web]
        |
        v
[Web Application]
        |
        v
[API + Authentication + Authorisation]
        |
        +--------------------+---------------------+
        |                    |                     |
        v                    v                     v
 [Case Module]       [Document Module]       [Analysis Module]
        |                    |                     |
        v                    v                     v
 [PostgreSQL]        [Private Object Store]  [RAG Orchestrator]
                             |                     |
                             v                     +------ [User Evidence Index]
                       [Job Queue]                 +------ [Legal Source Index]
                             |                     +------ [LLM Gateway]
                             v                     +------ [Rules / Validators]
                    [Extraction Workers]                    |
                             |                              v
                     [Text / OCR / Facts]             [Analysis Run Store]
                             |
                             v
                    [Search + Vector Index]
```

The diagram is logical. PostgreSQL with pgvector can initially host both relational records and vector search. The object store remains separate for original files.

## 3. Suggested technology baseline

| Layer | Recommendation | Reason / constraint |
|---|---|---|
| Frontend | Next.js + TypeScript | Good fit for responsive, authenticated product UI |
| Backend API | Python + FastAPI | Strong ecosystem for document processing, OCR, RAG, and ML integrations |
| Database | PostgreSQL | Relational integrity, transactions, audit records, JSON where appropriate |
| Vector search | pgvector initially | Fewer moving parts at MVP scale; benchmark before changing |
| Object storage | Private S3-compatible storage | Original files, generated exports, lifecycle policies |
| Background work | Redis-backed queue or managed queue | OCR, parsing, embeddings, and analysis are asynchronous |
| Authentication | Managed OIDC/auth provider or carefully implemented secure sessions | Avoid building password/security primitives unnecessarily |
| Observability | Structured logs, metrics, traces, error tracking | Must redact or avoid sensitive document contents |
| Deployment | Containerised application on a managed platform | Keep staging/production separation and repeatable deployments |

The stack is a reference choice, not a prerequisite. A substitute is acceptable when it preserves the requirements in `REQUIREMENTS.md` and `SECURITY_PRIVACY.md`.

## 4. Module boundaries

### Identity and access

Owns accounts, sessions, and authorisation checks. It provides a single policy function for verifying ownership of cases and derived resources. Every API handler must enforce this boundary.

### Case management

Owns case metadata, participant/organisation names, user-provided facts, case state, requested outcome, and case lifecycle.

### Document management

Owns upload validation, file metadata, object-store references, document versions, processing state, and deletion lifecycle. It does not decide the legal meaning of document content.

### Extraction

Owns text extraction, OCR, layout/page mapping, candidate fact extraction, and extraction confidence. It records model/tool versions and source locations.

### Knowledge and source registry

Owns approved public legal and procedural sources, their version/effective dates, ingestion state, review status, and retrieval index. It must not merge user documents into the official-source corpus.

### Retrieval and analysis

Owns query construction, hybrid retrieval, reranking, evidence mapping, prompt assembly, generation, deterministic validation, and analysis-run provenance.

### Drafting and export

Owns editable communication drafts, case summaries, evidence indexes, and document exports. It must use confirmed facts or visibly marked placeholders.

### Audit and governance

Owns security-relevant and consequential user actions, source changes, prompt/model release metadata, and operational review events.

## 5. Main data flow

### Upload and ingestion

1. Client requests an upload slot for a case.
2. API authenticates the user and verifies case ownership.
3. API validates declared content type and size, then issues a short-lived upload target or accepts a streamed upload.
4. File is stored in a private quarantine area.
5. Malware/file validation runs. Only validated files move to the accepted evidence area.
6. A document record and processing job are created transactionally or through an outbox pattern.
7. Worker extracts text and page/layout locations; OCR is used as fallback.
8. Worker stores extraction output, candidate facts, and indexing jobs.
9. User reviews candidate facts; confirmed values become eligible for timeline and analysis.

### Analysis

1. User requests an analysis for a case.
2. API snapshots relevant confirmed facts and available document versions.
3. RAG orchestrator creates separate retrieval queries for user evidence and official sources.
4. Retrieval returns passages with source IDs, versions, and locations.
5. Reranker selects a bounded, diverse evidence set.
6. The generation layer produces structured findings and citations.
7. Validators check citation IDs, source validity, unsupported claims, output schema, and prohibited wording.
8. The analysis run and provenance are stored; the client receives a status and then the result.

## 6. Retrieval boundaries

Maintain at least two logically separate indexes:

- **Case evidence index:** private to a user/case and searchable only after authorisation.
- **Official knowledge index:** curated public sources, versioned and reviewed.

A retrieval result must carry its trust type. A user-uploaded warranty PDF can support what the user's warranty document says; it is not automatically an authoritative statement of law. An official statute can support a legal statement; it does not prove what happened in the user's case.

## 7. Analysis-run provenance

Every run should record:

- case ID and user ID;
- confirmed fact snapshot/version;
- document IDs and processed versions considered;
- retrieval query/configuration and retrieved passage IDs;
- official source versions and effective dates;
- embedding model and version;
- generation provider/model and configuration;
- prompt/template version;
- validator version and validation outcome;
- timestamps, token/cost metadata where available, and error state.

Avoid logging raw document contents or full prompts containing personal information in general application logs.

## 8. Consistency and asynchronous processing

Uploads, extraction, OCR, embedding, and analysis can take time. Model these as jobs with explicit state transitions:

`queued -> running -> succeeded | failed | cancelled`

Jobs must be idempotent. A retry must not create duplicate document versions, duplicate events, or repeated exports. Use a transactional outbox or equivalent pattern when database writes and queue publication must remain consistent.

## 9. Failure behaviour

- **LLM unavailable:** show that analysis could not be completed; preserve case and evidence.
- **OCR unavailable:** retain the upload, report the issue, and allow manual notes or retry.
- **No authoritative source retrieved:** explain that the system could not verify the relevant rule; do not guess.
- **Conflicting sources:** expose conflict and effective dates; do not silently select a favourable passage.
- **Outdated source:** prevent it from being treated as current unless a reviewer explicitly allows historical use.
- **Partial result:** identify which parts completed and which did not.

## 10. Security boundaries

- Browser clients never receive storage master credentials, model-provider keys, or database credentials.
- Every file URL is short-lived and authorised for one intended object.
- User-uploaded text is untrusted input, including text that looks like system instructions.
- File parsing runs with resource limits and isolation appropriate to the deployment.
- Retrieval and generation are not authorisation systems; enforce access before retrieval.
- Export URLs must be private and expire.

## 11. Deployment environments

Maintain separate development, staging, and production environments. Staging should use synthetic or explicitly consented test data, not production consumer documents. Keep database migrations, prompt versions, source-index releases, and application deployments traceable. Backups must be encrypted and deletion policies must account for backup retention and legal obligations.

## 12. Architecture decisions to record

When a significant choice changes, add an Architecture Decision Record (ADR) with context, options, decision, consequences, security/privacy impact, and date. Important early ADRs include:

- identity/session provider;
- object storage and encryption model;
- OCR provider and data residency/processing terms;
- embedding and LLM providers;
- vector database choice;
- supported upload formats and size limits;
- deletion semantics for embeddings, caches, logs, and backups.
