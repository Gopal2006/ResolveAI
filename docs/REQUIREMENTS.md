# Product and System Requirements

This document turns the product specification into testable requirements. `P0` means required for the first usable MVP, `P1` means valuable soon after MVP, and `P2` means later.

## 1. Functional requirements

### Identity and access

| ID | Priority | Requirement | Acceptance criteria |
|---|---|---|---|
| FR-001 | P0 | Users can register, sign in, and sign out. | Authenticated routes reject unauthenticated access; session expiry is handled safely. |
| FR-002 | P0 | Users can access only their own cases and files. | Automated tests verify cross-user reads, writes, exports, and deletes are denied. |
| FR-003 | P1 | Users can manage active sessions. | A user can revoke sessions; revoked credentials stop working. |

### Case management

| ID | Priority | Requirement | Acceptance criteria |
|---|---|---|---|
| FR-010 | P0 | A user can create a consumer-dispute case. | Required fields are validated; optional/unknown facts may remain unknown. |
| FR-011 | P0 | A user can view and update case details. | Changes are persisted and relevant changes are audited. |
| FR-012 | P0 | A user can delete a case. | Deletion follows the documented retention/deletion policy and removes access immediately. |
| FR-013 | P1 | A user can archive and reopen a case. | Archived cases remain private and are excluded from active-case views. |

### Documents and extraction

| ID | Priority | Requirement | Acceptance criteria |
|---|---|---|---|
| FR-020 | P0 | A user can upload supported evidence files. | File type, size, ownership, and malware checks run before processing. |
| FR-021 | P0 | The system extracts text from supported PDFs and images. | Each extraction result records document version, page/location, and processing status. |
| FR-022 | P0 | The system uses OCR when text extraction is unavailable or inadequate. | OCR output is marked as OCR-derived and lower-confidence until reviewed. |
| FR-023 | P0 | The user can inspect extracted facts and their source locations. | A fact can be opened at its source page/region where technically available. |
| FR-024 | P0 | The user can confirm, correct, or reject extracted facts. | The original extraction is retained for audit; the user's correction becomes the active value. |
| FR-025 | P1 | The user can delete an individual document. | The file becomes inaccessible immediately and deletion propagates to derived artefacts under policy. |
| FR-026 | P1 | The system detects duplicate uploads. | A duplicate is flagged using a content hash; the user chooses whether to keep both records. |

### Timeline and analysis

| ID | Priority | Requirement | Acceptance criteria |
|---|---|---|---|
| FR-030 | P0 | The system creates a timeline from confirmed facts and extracted events. | Every event has a source type and can link to one or more evidence locations. |
| FR-031 | P0 | The system detects material inconsistencies. | Conflicting dates, amounts, product identifiers, and explanations are shown side by side. |
| FR-032 | P0 | The system retrieves relevant official legal/procedural sources. | Retrieved passages retain source ID, version, effective dates, and exact location. |
| FR-033 | P0 | The system generates an evidence-backed case assessment. | Material factual and legal claims have evidence/source references; unsupported claims are omitted or labelled uncertain. |
| FR-034 | P0 | The system identifies missing information. | Questions are specific, explain why they matter, and do not ask for facts already confirmed. |
| FR-035 | P0 | The user can rerun analysis after correcting facts or adding evidence. | Each run is versioned and records the input document/fact/source versions. |
| FR-036 | P1 | The system supports comparison of a warranty/policy clause with a company response. | The output quotes relevant passages and explains the apparent relationship without treating it as a definitive legal finding. |

### Actions and exports

| ID | Priority | Requirement | Acceptance criteria |
|---|---|---|---|
| FR-040 | P0 | The user can generate an editable escalation draft. | Drafts use only verified case facts and clearly mark placeholders/unknowns. |
| FR-041 | P0 | The user can generate a case summary and evidence index. | Each listed event/fact points to the corresponding evidence. |
| FR-042 | P1 | The user can export a complaint-preparation pack. | Export includes case summary, timeline, evidence index, source list, and a review disclaimer. |
| FR-043 | P2 | The system can provide guided links to official grievance channels. | Destination URLs are maintained in a reviewed registry and are not inferred by the model. |

### Governance and audit

| ID | Priority | Requirement | Acceptance criteria |
|---|---|---|---|
| FR-050 | P0 | The system records important case and processing actions. | Audit records include actor, action, target, timestamp, and outcome without unnecessary sensitive payloads. |
| FR-051 | P0 | The system tracks legal-source versions. | A source can be superseded, withdrawn, or assigned an effective date without erasing historical analysis provenance. |
| FR-052 | P0 | The system records model and prompt versions for analysis runs. | An analysis can be traced to the model/provider, prompt version, retrieval configuration, and source snapshot. |
| FR-053 | P1 | An authorised reviewer can disable a faulty source or analysis version. | New runs stop using disabled sources/configurations; past runs remain auditable. |

## 2. Non-functional requirements

| ID | Category | Requirement | Initial target / verification |
|---|---|---|---|
| NFR-001 | Security | Case data is tenant-isolated. | Automated authorisation tests cover every case/document/analysis endpoint. |
| NFR-002 | Security | Data is encrypted in transit and at rest. | TLS in transit; managed encryption for database, object store, and backups. |
| NFR-003 | Privacy | Private evidence is not used for model training by default. | Provider contracts/configuration and product disclosures are reviewed. |
| NFR-004 | Reliability | Long-running processing is asynchronous. | Upload API returns a job/status identifier; retries are idempotent. |
| NFR-005 | Reliability | A failed AI provider does not destroy the case. | Stored evidence and case records remain accessible; failure is clearly reported. |
| NFR-006 | Explainability | Outputs are traceable to exact source versions and locations. | Citation validation is part of automated release tests. |
| NFR-007 | Accessibility | Core workflows work on mobile and desktop. | Keyboard navigation, readable contrast, screen-reader labels, responsive layout. |
| NFR-008 | Performance | Normal case navigation is responsive. | Establish baseline; target p95 under 500 ms for non-AI reads at MVP scale, excluding external calls. |
| NFR-009 | Performance | AI work does not block the UI. | Users see queued, processing, completed, and failed states. |
| NFR-010 | Maintainability | Domain logic is separated from model/provider code. | Provider changes do not require changes to case-domain interfaces. |
| NFR-011 | Observability | Jobs and requests are diagnosable. | Structured logs, trace/correlation IDs, metrics, and redaction of sensitive content. |
| NFR-012 | Portability | Data can be exported and deleted. | Documented export and deletion workflows are tested end to end. |

## 3. Validation and error states

The UI and API must handle at least these conditions explicitly:

- unsupported file type;
- file too large;
- password-protected or corrupt PDF;
- scanned document with poor OCR quality;
- empty or irrelevant document;
- duplicate upload;
- upload interrupted;
- extraction or indexing job timeout;
- no relevant legal source found;
- stale or superseded source detected;
- model provider unavailable or rate-limited;
- conflicting facts that cannot be reconciled;
- user has not confirmed a critical extracted fact;
- user attempts to access another user's case;
- deletion is pending in a derived system.

Do not convert a failure state into a confident-looking answer.

## 4. MVP acceptance scenario

**Scenario:** A consumer buys a laptop, experiences a hardware fault during the apparent warranty period, and receives a warranty rejection.

The MVP passes when the user can:

1. create a case and identify the product, seller, and requested outcome;
2. upload an invoice, warranty document, service report, and company email;
3. see extracted purchase date, model, warranty language, fault description, service date, and rejection reason with source locations;
4. confirm or correct those facts;
5. see a timeline with all important communications;
6. see an analysis that distinguishes confirmed facts, company statements, possible issues, missing information, and applicable official sources;
7. open each citation and verify the passage;
8. generate and edit a factual escalation draft;
9. export a summary and evidence index;
10. delete the case and have access to its documents revoked.

## 5. Requirement change policy

A requirement change must state: the problem it solves, affected user journey, privacy/security implications, data-model impact, acceptance criteria, and whether it changes the MVP boundary. Legal changes must also identify the official source and effective date.
