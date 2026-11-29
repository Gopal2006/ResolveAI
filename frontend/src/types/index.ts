// ============================================================
// ResolveAI — Core shared types (frontend)
// These mirror the API contract in docs/API.md and DATA_MODEL.md
// ============================================================

export type CaseStatus =
  | "draft"
  | "active"
  | "waiting"
  | "resolved"
  | "closed"
  | "archived";

export type RequestedOutcome =
  | "repair_or_replacement"
  | "refund"
  | "service_completion"
  | "explanation"
  | "other";

export type DocumentStatus =
  | "quarantined"
  | "accepted"
  | "processing"
  | "ready"
  | "failed"
  | "deletion_pending"
  | "deleted";

export type FactReviewStatus =
  | "unreviewed"
  | "confirmed"
  | "corrected"
  | "rejected";

export type EventOrigin = "user_entered" | "extracted" | "imported";

export type EventConfirmationStatus =
  | "unreviewed"
  | "confirmed"
  | "corrected"
  | "disputed";

export type EventDatePrecision =
  | "exact"
  | "date_only"
  | "month_only"
  | "approximate"
  | "unknown";

export type AnalysisStatus =
  | "queued"
  | "running"
  | "succeeded"
  | "failed"
  | "cancelled";

export type FindingClaimType =
  | "user_statement"
  | "document_fact"
  | "legal_information"
  | "inference"
  | "unknown";

// ---- API entities ----

export interface ApiError {
  error: {
    code: string;
    message: string;
    request_id: string;
    details: unknown[];
  };
}

export interface Case {
  id: string;
  title: string;
  category: string;
  product_or_service: string;
  model_or_identifier: string | null;
  seller_name: string | null;
  manufacturer_name: string | null;
  purchase_date: string | null;
  location: { state: string; city: string } | null;
  issue_summary: string;
  requested_outcome: RequestedOutcome;
  status: CaseStatus;
  created_at: string;
  updated_at: string;
}

export interface Document {
  id: string;
  case_id: string;
  original_filename: string;
  detected_media_type: string | null;
  size_bytes: number;
  status: DocumentStatus;
  uploaded_at: string;
  extraction_status?: "pending" | "running" | "succeeded" | "failed";
}

export interface ExtractedFact {
  id: string;
  case_id: string;
  document_version_id: string | null;
  field_key: string;
  raw_value: unknown;
  normalised_value: unknown;
  source_location: {
    page?: number;
    span?: [number, number];
  } | null;
  extraction_method: string;
  extraction_confidence: number | null;
  review_status: FactReviewStatus;
  reviewed_at: string | null;
  created_at: string;
}

export interface CaseEvent {
  id: string;
  case_id: string;
  event_type: string;
  event_at: string | null;
  event_date_precision: EventDatePrecision;
  actor: string;
  description: string;
  origin: EventOrigin;
  confirmation_status: EventConfirmationStatus;
  created_at: string;
  updated_at: string;
}

export interface Finding {
  id: string;
  analysis_run_id: string;
  category: string;
  claim_type: FindingClaimType;
  statement: string;
  uncertainty: string | null;
  counterpoints: unknown[];
  created_at: string;
}

export interface AnalysisRun {
  id: string;
  case_id: string;
  status: AnalysisStatus;
  model_provider: string | null;
  started_at: string | null;
  completed_at: string | null;
  error_code: string | null;
  findings?: Finding[];
}

export interface Draft {
  id: string;
  case_id: string;
  draft_type: string;
  body: string;
  version: number;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface JobStatus {
  id: string;
  type: string;
  status: "queued" | "running" | "succeeded" | "failed" | "cancelled";
  progress: { completed_units: number; total_units: number } | null;
  created_at: string;
  updated_at: string;
  error: string | null;
}

export interface UploadIntent {
  document_id: string;
  upload_url: string;
  upload_method: "PUT" | "POST";
  expires_at: string;
  required_headers: Record<string, string>;
}

// ---- Pagination ----

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  per_page: number;
}

// ---- Admin types ----

export interface AdminUser {
  id: string;
  email: string;
  display_name: string;
  role: "consumer" | "admin";
  status: "active" | "disabled";
  cases_count: number;
  created_at: string;
  updated_at: string;
}

export interface AdminOverviewResponse {
  users: {
    total: number;
    active: number;
    disabled: number;
    admins: number;
    consumers: number;
  };
  cases: {
    total: number;
    draft: number;
    active: number;
    waiting: number;
    resolved: number;
    closed: number;
    archived: number;
  };
  documents: {
    total: number;
    ready: number;
    processing: number;
    failed: number;
  };
  analyses: {
    total: number;
    succeeded: number;
    failed: number;
    queued_or_running: number;
  };
  jobs: {
    queued: number;
    running: number;
    succeeded: number;
    failed: number;
  };
  legal_sources: {
    sources_count: number;
    current_versions_count: number;
    upcoming_versions_count: number;
    chunks_count: number;
  };
}

export interface LegalSourceVersion {
  id: string;
  version_label: string;
  published_at: string | null;
  effective_from: string | null;
  effective_to: string | null;
  retrieved_at: string | null;
  status: "current" | "upcoming" | "superseded" | "withdrawn";
  content_sha256: string | null;
  last_checked_at: string | null;
  reviewed_by: string | null;
}

export interface LegalSource {
  id: string;
  document_identifier: string;
  canonical_title: string;
  source_type: "act" | "rule" | "regulation" | "guideline" | "notification" | "procedural";
  issuing_authority: string;
  jurisdiction: string;
  canonical_url: string;
  versions: LegalSourceVersion[];
}

export interface AdminJob {
  id: string;
  job_type: string;
  target_id: string;
  case_id: string | null;
  status: "queued" | "running" | "succeeded" | "failed";
  retry_count: number;
  completed_units: number | null;
  total_units: number | null;
  error: string | null;
  created_at: string;
  updated_at: string;
}

export interface AdminAuditEvent {
  id: string;
  actor_user_id: string | null;
  case_id: string | null;
  action: string;
  target_type: string;
  target_id: string;
  outcome: string;
  request_id: string | null;
  metadata: Record<string, unknown> | null;
  created_at: string;
}

export interface IngestLegalSourceBody {
  document_identifier: string;
  canonical_title: string;
  source_type: "act" | "rule" | "regulation" | "guideline" | "notification" | "procedural";
  issuing_authority: string;
  jurisdiction?: string;
  canonical_url: string;
  version_label: string;
  published_at?: string;
  effective_from?: string;
  effective_to?: string;
  status?: "current" | "upcoming" | "superseded" | "withdrawn";
  review_notes?: string;
  raw_text: string;
}

