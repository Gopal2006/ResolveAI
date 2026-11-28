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

