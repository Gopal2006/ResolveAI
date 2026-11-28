# Data Model

## 1. Design principles

- Every customer-owned entity is scoped to a user/account and, where relevant, a case.
- Original files are stored in private object storage; the database stores metadata and opaque storage keys.
- Derived text, OCR, extracted facts, and embeddings retain provenance to the exact document version.
- User corrections do not overwrite the original extraction record.
- Legal sources are versioned independently of user cases.
- Generated analyses are immutable snapshots; a new analysis creates a new run.
- Deletion must cover originals and derived data according to the documented retention policy.

The following is a logical model, not a final migration script. Choose UUIDs or another non-guessable identifier format consistently.

## 2. Main entities

### `users`

| Field | Type | Notes |
|---|---|---|
| id | UUID | Primary key |
| email | text | Unique; verify before enabling account recovery |
| display_name | text | Optional |
| created_at | timestamptz | Account creation |
| updated_at | timestamptz | Last update |
| status | enum | active, disabled, deletion_pending |

Authentication secrets should be owned by a trusted identity provider or stored using a reviewed authentication design; do not store plaintext passwords.

### `cases`

| Field | Type | Notes |
|---|---|---|
| id | UUID | Primary key |
| owner_user_id | UUID | FK to users |
| title | text | User-editable |
| category | text | E.g. electronics, appliance, service |
| product_or_service | text | User supplied |
| model_or_identifier | text | Optional; treat as sensitive where applicable |
| seller_name | text | Optional |
| manufacturer_name | text | Optional |
| purchase_date | date | Nullable until known/confirmed |
| location_state | text | Optional; collect only when relevant |
| location_city | text | Optional; collect only when relevant |
| issue_summary | text | User's account of the issue |
| requested_outcome | text | Repair, replacement, refund, service, explanation, other |
| status | enum | draft, active, waiting, resolved, closed, archived |
| created_at / updated_at | timestamptz | Timestamps |
| deleted_at | timestamptz | Nullable; deletion lifecycle |

### `documents`

Represents a logical upload.

| Field | Type | Notes |
|---|---|---|
| id | UUID | Primary key |
| case_id | UUID | FK to cases |
| uploaded_by_user_id | UUID | FK to users |
| original_filename | text | Sanitised for display |
| detected_media_type | text | Determined by file inspection |
| size_bytes | bigint | Validated size |
| content_sha256 | text | Duplicate detection and integrity |
| storage_key | text | Opaque private object reference |
| status | enum | quarantined, accepted, processing, ready, failed, deletion_pending, deleted |
| uploaded_at | timestamptz | Timestamp |
| deleted_at | timestamptz | Nullable |

### `document_versions`

| Field | Type | Notes |
|---|---|---|
| id | UUID | Primary key |
| document_id | UUID | FK to documents |
| version_number | integer | Monotonically increasing |
| storage_key | text | Original or replacement object key |
| content_sha256 | text | Integrity |
| extraction_status | enum | pending, running, succeeded, failed |
| extraction_tool | text | Parser/OCR tool |
| extraction_tool_version | text | Version |
| language_detected | text | Nullable |
| page_count | integer | Nullable |
| created_at | timestamptz | Timestamp |

### `document_pages`

Stores extracted page-level information.

| Field | Type | Notes |
|---|---|---|
| id | UUID | Primary key |
| document_version_id | UUID | FK to document_versions |
| page_number | integer | 1-based |
| extracted_text | text | Access-controlled derived content |
| extraction_method | text | pdf_text, OCR, manual |
| quality_metadata | jsonb | OCR and parsing warnings |

### `extracted_facts`

| Field | Type | Notes |
|---|---|---|
| id | UUID | Primary key |
| case_id | UUID | FK to cases |
| document_version_id | UUID | Nullable for user-entered facts |
| field_key | text | E.g. purchase_date, warranty_duration |
| raw_value | jsonb | Original extracted value |
| normalised_value | jsonb | Parsed/normalised value |
| source_location | jsonb | Page, span, bounding box |
| extraction_method | text | Tool/model used |
| extraction_confidence | numeric | Store as uncalibrated score unless tested |
| review_status | enum | unreviewed, confirmed, corrected, rejected |
| reviewed_by_user_id | UUID | Nullable FK to users |
| reviewed_at | timestamptz | Nullable |
| created_at | timestamptz | Timestamp |

### `case_events`

| Field | Type | Notes |
|---|---|---|
| id | UUID | Primary key |
| case_id | UUID | FK to cases |
| event_type | text | purchase, complaint, call, repair, rejection, delivery, other |
| event_at | timestamptz | Nullable; keep precision separately |
| event_date_precision | enum | exact, date_only, month_only, approximate, unknown |
| actor | text | consumer, seller, manufacturer, service_centre, platform, unknown |
| description | text | Plain-language event |
| origin | enum | user_entered, extracted, imported |
| confirmation_status | enum | unreviewed, confirmed, corrected, disputed |
| created_at / updated_at | timestamptz | Timestamps |

### `evidence_links`

Links a fact, event, or finding to the source that supports or contradicts it.

| Field | Type | Notes |
|---|---|---|
| id | UUID | Primary key |
| case_id | UUID | FK to cases |
| target_type | text | extracted_fact, case_event, finding, draft_statement |
| target_id | UUID | Target identifier; enforce integrity in application or via dedicated tables |
| document_version_id | UUID | FK to document_versions |
| location | jsonb | Page/span/bounding box |
| relationship | enum | supports, contradicts, mentions, derived_from |
| created_at | timestamptz | Timestamp |

### `legal_sources`

Logical source identity, such as an Act, rule, notification, or official guidance page.

| Field | Type | Notes |
|---|---|---|
| id | UUID | Primary key |
| canonical_title | text | Official title |
| source_type | text | act, rule, regulation, notification, official_guidance, portal |
| issuing_authority | text | Issuer |
| jurisdiction | text | E.g. India, central |
| canonical_url | text | Official URL |
| review_status | enum | pending, approved, disabled |
| created_at / updated_at | timestamptz | Timestamps |

### `legal_source_versions`

| Field | Type | Notes |
|---|---|---|
| id | UUID | Primary key |
| legal_source_id | UUID | FK to legal_sources |
| version_label | text | Gazette number/date, revision, or content hash |
| published_at | date | Nullable |
| effective_from | date | Nullable but important |
| effective_to | date | Nullable |
| status | enum | current, upcoming, superseded, withdrawn, historical, under_review |
| content_sha256 | text | Content integrity |
| last_checked_at | timestamptz | Last official-source verification |
| reviewed_by | text | Reviewer identity/role |
| review_notes | text | Optional |

### `legal_source_chunks`

| Field | Type | Notes |
|---|---|---|
| id | UUID | Primary key |
| source_version_id | UUID | FK to legal_source_versions |
| locator | jsonb | Section/rule/page/paragraph anchor |
| text | text | Indexed passage |
| token_count | integer | Approximate token count |
| embedding | vector | If using pgvector; dimensions depend on model |
| text_search_document | tsvector | If using PostgreSQL full-text search |

### `analysis_runs`

| Field | Type | Notes |
|---|---|---|
| id | UUID | Primary key |
| case_id | UUID | FK to cases |
| requested_by_user_id | UUID | FK to users |
| status | enum | queued, running, succeeded, failed, cancelled |
| model_provider | text | Provider abstraction key |
| model_name_version | text | Model/version |
| prompt_version | text | Prompt/template version |
| retrieval_config_version | text | Retrieval settings |
| source_snapshot | jsonb | Source-version IDs used |
| fact_snapshot_hash | text | Hash of facts snapshot |
| started_at / completed_at | timestamptz | Timestamps |
| error_code | text | Safe machine-readable failure code |

### `findings`

| Field | Type | Notes |
|---|---|---|
| id | UUID | Primary key |
| analysis_run_id | UUID | FK to analysis_runs |
| category | text | warranty, defect, delay, communication, procedure, other |
| claim_type | enum | user_statement, document_fact, legal_information, inference, unknown |
| statement | text | Plain-language finding |
| uncertainty | text | Explanation, not just a score |
| counterpoints | jsonb | Contrary evidence/limitations |
| created_at | timestamptz | Timestamp |

Finding-to-evidence and finding-to-law relationships should use explicit join tables or `evidence_links` plus a separate legal citation table. Do not store citations only as unvalidated strings in generated JSON.

### Supporting tables

- `legal_citations`: finding ID, legal source version ID, chunk ID, quoted span/locator, citation role.
- `analysis_retrievals`: analysis run ID, query category, retrieved chunk ID, rank, score metadata.
- `drafts`: case ID, optional analysis run ID, draft type, body, version, status, timestamps.
- `processing_jobs`: job type, target ID, idempotency key, status, retry count, timestamps.
- `audit_events`: actor, action, target, timestamp, request/correlation ID, outcome, minimal metadata.
- `consents`: user, purpose, version of notice, accepted/revoked timestamp.

## 3. Relationships

```text
User 1---N Case
Case 1---N Document
Document 1---N DocumentVersion
DocumentVersion 1---N DocumentPage
Case 1---N ExtractedFact
Case 1---N CaseEvent
Case 1---N AnalysisRun
AnalysisRun 1---N Finding
Finding N---N EvidenceLocation
Finding N---N LegalSourceChunk
LegalSource 1---N LegalSourceVersion
LegalSourceVersion 1---N LegalSourceChunk
Case 1---N Draft
```

## 4. Important constraints and indexes

- Add indexes on `cases.owner_user_id`, `documents.case_id`, `case_events.case_id`, `analysis_runs.case_id`, and all foreign keys used in joins.
- Add uniqueness constraints for `(document_id, version_number)` and stable idempotency keys.
- Consider row-level security as defence in depth, not a replacement for API authorisation.
- Scope vector queries by case/user before ranking results.
- Keep source versions immutable after approval; publish a new version when content changes.
- Store timezone-aware timestamps; keep date-only legal facts as `date` values.
- Do not expose internal object-store keys or sequential database IDs in public URLs.

## 5. Deletion and retention

Deletion is a workflow, not just a database cascade. It must cover object storage, extracted text, OCR output, indexes, embeddings, caches, generated exports, and any replicas. Backups may have separate expiry windows; disclose those accurately. Keep only the minimum audit metadata needed to demonstrate that deletion was requested and completed, subject to a reviewed retention policy.

## 6. Data-model implementation notes

Use migrations and test them against realistic data. Validate JSON fields at application boundaries. Do not let generated model output write directly into canonical tables without schema validation and permission checks. Store a model's raw extraction separately from user-confirmed values.
