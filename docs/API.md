# API Contract (Proposed)

This document describes a REST API baseline for the MVP. It is a contract proposal, not a statement that these endpoints already exist.

## 1. Conventions

- Base path: `/api/v1`
- Content type: `application/json` unless uploading a binary file.
- Authentication: secure session cookie or bearer token issued by the configured identity provider.
- IDs: opaque UUID-like identifiers.
- Timestamps: ISO 8601 UTC strings.
- Errors: consistent machine-readable envelope.
- Every case-scoped endpoint must authenticate the caller and verify case ownership.
- Never accept a `user_id` from the client as proof of ownership.

### Error envelope

```json
{
  "error": {
    "code": "CASE_NOT_FOUND",
    "message": "The requested case could not be found.",
    "request_id": "req_01J...",
    "details": []
  }
}
```

Avoid revealing whether another user's case exists. Use a not-found response for inaccessible resources where appropriate.

## 2. Cases

### `POST /cases`

Create a case.

Request:

```json
{
  "title": "Laptop warranty rejection",
  "category": "electronics",
  "product_or_service": "Laptop",
  "model_or_identifier": "Example model",
  "seller_name": "Example retailer",
  "manufacturer_name": "Example manufacturer",
  "purchase_date": "2026-03-14",
  "location": {
    "state": "Rajasthan",
    "city": "Jaipur"
  },
  "issue_summary": "The laptop developed a display fault and the warranty claim was rejected.",
  "requested_outcome": "repair_or_replacement"
}
```

Response: `201 Created` with a case object. Fields that the user does not know may be omitted or `null`.

### `GET /cases`

Return the authenticated user's cases with pagination and optional filters (`status`, `updated_after`). Never return another user's cases.

### `GET /cases/{case_id}`

Return case details, processing summary, and counts. Avoid returning file contents or signed file URLs by default.

### `PATCH /cases/{case_id}`

Partially update user-editable case metadata. Server-owned fields such as owner, status transitions, and audit metadata must not be freely overwritten.

### `DELETE /cases/{case_id}`

Start the documented deletion workflow. Return `202 Accepted` with a deletion job/status identifier when work is asynchronous. Access should be revoked immediately.

## 3. Documents

### `POST /cases/{case_id}/documents/upload-intents`

Create a short-lived upload intent after checking case ownership and declared size/type.

Request:

```json
{
  "filename": "invoice.pdf",
  "content_type": "application/pdf",
  "size_bytes": 248120
}
```

Response:

```json
{
  "document_id": "doc_opaque_id",
  "upload_url": "https://storage.example/short-lived-signed-url",
  "upload_method": "PUT",
  "expires_at": "2026-11-27T12:00:00Z",
  "required_headers": {
    "Content-Type": "application/pdf"
  }
}
```

The URL above is illustrative only. Signed URLs must be short-lived, scoped to one object, and not logged.

### `POST /cases/{case_id}/documents/{document_id}/complete`

Confirm that upload finished and enqueue validation/extraction. The server verifies that the object matches the upload intent.

### `GET /cases/{case_id}/documents`

List documents and processing status. Do not expose storage keys.

### `GET /cases/{case_id}/documents/{document_id}`

Return metadata and extraction status.

### `DELETE /cases/{case_id}/documents/{document_id}`

Start document deletion and remove immediate user access.

## 4. Extracted facts and events

### `GET /cases/{case_id}/facts`

Return candidate and reviewed facts, including source locations and review status.

### `PATCH /cases/{case_id}/facts/{fact_id}`

Confirm, correct, or reject an extracted fact.

Request:

```json
{
  "review_status": "corrected",
  "value": "2026-03-15",
  "correction_note": "The invoice date is 15 March, not 14 March."
}
```

Keep the original extraction immutable and store the reviewed value separately or as a new version.

### `GET /cases/{case_id}/timeline`

Return events sorted by event date, with unknown/approximate dates represented explicitly.

### `POST /cases/{case_id}/events`

Create a user-entered timeline event. The server records the origin as `user_entered`.

### `PATCH /cases/{case_id}/events/{event_id}`

Update a user-editable event. Preserve the audit history.

## 5. Analysis

### `POST /cases/{case_id}/analyses`

Queue an analysis using a snapshot of confirmed facts, available document versions, and approved legal-source versions.

Request:

```json
{
  "analysis_type": "case_assessment",
  "include_draft": false,
  "language": "en"
}
```

Response: `202 Accepted`.

```json
{
  "analysis_id": "analysis_opaque_id",
  "status": "queued",
  "status_url": "/api/v1/cases/case_opaque_id/analyses/analysis_opaque_id"
}
```

### `GET /cases/{case_id}/analyses/{analysis_id}`

Return status, findings, missing-information questions, citations, and provenance summary when complete. Do not expose internal prompts, provider secrets, or other users' content.

### `GET /cases/{case_id}/analyses/{analysis_id}/citations/{citation_id}`

Resolve a citation to its source metadata and relevant passage/location. For private evidence, verify case ownership before returning content.

## 6. Drafts and exports

### `POST /cases/{case_id}/drafts`

Create an editable draft using a selected analysis and user-confirmed facts.

Request:

```json
{
  "draft_type": "company_escalation_email",
  "analysis_id": "analysis_opaque_id",
  "tone": "clear_and_firm",
  "language": "en"
}
```

### `PATCH /cases/{case_id}/drafts/{draft_id}`

Save user edits. Preserve version history where practical.

### `POST /cases/{case_id}/exports`

Queue an export (`case_summary`, `evidence_index`, or `complaint_preparation_pack`). Return a job ID. Do not automatically file or send an export.

### `GET /cases/{case_id}/exports/{export_id}`

Return status and, when complete, a short-lived authorised download link.

## 7. Job status

Use a common job representation:

```json
{
  "id": "job_opaque_id",
  "type": "document_extraction",
  "status": "running",
  "progress": {
    "completed_units": 2,
    "total_units": 5
  },
  "created_at": "2026-11-27T11:00:00Z",
  "updated_at": "2026-11-27T11:00:12Z",
  "error": null
}
```

Progress may be unavailable; do not invent percentages.

## 8. Validation and status codes

Use conventional status codes: `200`, `201`, `202`, `204`, `400`, `401`, `403` where disclosure is safe, `404`, `409`, `413`, `415`, `422`, `429`, and `5xx`.

Validate all input server-side. Apply rate limits to authentication, upload intent creation, analysis requests, exports, and expensive search operations.

## 9. API security requirements

- Check ownership on every nested route, not only when loading the parent page.
- Use CSRF protections when cookie-based authentication is used.
- Restrict CORS to known frontend origins.
- Avoid logging credentials, signed URLs, file contents, personal identifiers, or full prompts.
- Make upload completion idempotent.
- Use idempotency keys for expensive creation endpoints where retries are possible.
- Return generic errors for sensitive authorisation failures.
- Keep internal provider/model details behind server-side abstractions.
