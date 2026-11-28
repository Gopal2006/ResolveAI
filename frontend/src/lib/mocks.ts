// ============================================================
// ResolveAI — Mock fixtures (dev/testing only)
// NEVER import these in production code paths.
// Gate behind NEXT_PUBLIC_USE_MOCKS=true
// ============================================================

import type { Case, Document, ExtractedFact, CaseEvent, AnalysisRun } from "@/types";

export const MOCK_CASES: Case[] = [
  {
    id: "case_mock_001",
    title: "Laptop warranty rejection — Dell XPS 15",
    category: "electronics",
    product_or_service: "Laptop",
    model_or_identifier: "Dell XPS 15 9530",
    seller_name: "Reliance Digital",
    manufacturer_name: "Dell Technologies",
    purchase_date: "2026-03-14",
    location: { state: "Rajasthan", city: "Jaipur" },
    issue_summary:
      "The laptop developed a display fault (backlight failure) within 8 months of purchase. The authorised service centre rejected the warranty claim citing physical damage, which I dispute.",
    requested_outcome: "repair_or_replacement",
    status: "active",
    created_at: "2026-10-01T09:00:00Z",
    updated_at: "2026-11-15T14:32:00Z",
  },
  {
    id: "case_mock_002",
    title: "Missing e-commerce order — Flipkart",
    category: "ecommerce",
    product_or_service: "Air purifier",
    model_or_identifier: null,
    seller_name: "Flipkart",
    manufacturer_name: null,
    purchase_date: "2026-10-20",
    location: { state: "Karnataka", city: "Bengaluru" },
    issue_summary:
      "The order was marked delivered on the app but was never received. Customer support has closed the ticket without resolving the issue.",
    requested_outcome: "refund",
    status: "draft",
    created_at: "2026-11-01T11:00:00Z",
    updated_at: "2026-11-01T11:00:00Z",
  },
];

export const MOCK_DOCUMENTS: Document[] = [
  {
    id: "doc_mock_001",
    case_id: "case_mock_001",
    original_filename: "Dell_Purchase_Invoice.pdf",
    detected_media_type: "application/pdf",
    size_bytes: 248120,
    status: "ready",
    uploaded_at: "2026-10-01T09:15:00Z",
    extraction_status: "succeeded",
  },
  {
    id: "doc_mock_002",
    case_id: "case_mock_001",
    original_filename: "Warranty_Card.jpg",
    detected_media_type: "image/jpeg",
    size_bytes: 1024000,
    status: "ready",
    uploaded_at: "2026-10-01T09:20:00Z",
    extraction_status: "succeeded",
  },
  {
    id: "doc_mock_003",
    case_id: "case_mock_001",
    original_filename: "Service_Centre_Report.pdf",
    detected_media_type: "application/pdf",
    size_bytes: 185440,
    status: "processing",
    uploaded_at: "2026-11-15T14:30:00Z",
    extraction_status: "running",
  },
];

export const MOCK_FACTS: ExtractedFact[] = [
  {
    id: "fact_001",
    case_id: "case_mock_001",
    document_version_id: "dv_001",
    field_key: "purchase_date",
    raw_value: "14-03-2026",
    normalised_value: "2026-03-14",
    source_location: { page: 1 },
    extraction_method: "pdf_text",
    extraction_confidence: 0.97,
    review_status: "confirmed",
    reviewed_at: "2026-10-02T10:00:00Z",
    created_at: "2026-10-01T09:30:00Z",
  },
  {
    id: "fact_002",
    case_id: "case_mock_001",
    document_version_id: "dv_001",
    field_key: "invoice_amount",
    raw_value: "₹1,34,990",
    normalised_value: 134990,
    source_location: { page: 1 },
    extraction_method: "pdf_text",
    extraction_confidence: 0.99,
    review_status: "confirmed",
    reviewed_at: "2026-10-02T10:01:00Z",
    created_at: "2026-10-01T09:30:00Z",
  },
  {
    id: "fact_003",
    case_id: "case_mock_001",
    document_version_id: "dv_002",
    field_key: "warranty_duration",
    raw_value: "1 year comprehensive warranty",
    normalised_value: "12 months",
    source_location: { page: 1 },
    extraction_method: "ocr",
    extraction_confidence: 0.81,
    review_status: "unreviewed",
    reviewed_at: null,
    created_at: "2026-10-01T09:35:00Z",
  },
  {
    id: "fact_004",
    case_id: "case_mock_001",
    document_version_id: "dv_003",
    field_key: "rejection_reason",
    raw_value: "Physical damage to LCD panel — not covered under warranty",
    normalised_value: "Physical damage",
    source_location: { page: 2 },
    extraction_method: "pdf_text",
    extraction_confidence: 0.94,
    review_status: "unreviewed",
    reviewed_at: null,
    created_at: "2026-11-15T15:00:00Z",
  },
];

export const MOCK_TIMELINE: CaseEvent[] = [
  {
    id: "evt_001",
    case_id: "case_mock_001",
    event_type: "purchase",
    event_at: "2026-03-14T00:00:00Z",
    event_date_precision: "date_only",
    actor: "consumer",
    description: "Purchased Dell XPS 15 laptop from Reliance Digital, Jaipur for ₹1,34,990.",
    origin: "extracted",
    confirmation_status: "confirmed",
    created_at: "2026-10-01T09:30:00Z",
    updated_at: "2026-10-02T10:00:00Z",
  },
  {
    id: "evt_002",
    case_id: "case_mock_001",
    event_type: "complaint",
    event_at: "2026-11-01T00:00:00Z",
    event_date_precision: "date_only",
    actor: "consumer",
    description: "Reported display backlight failure to Dell customer support. Ticket raised.",
    origin: "user_entered",
    confirmation_status: "confirmed",
    created_at: "2026-11-01T12:00:00Z",
    updated_at: "2026-11-01T12:00:00Z",
  },
  {
    id: "evt_003",
    case_id: "case_mock_001",
    event_type: "rejection",
    event_at: "2026-11-15T00:00:00Z",
    event_date_precision: "date_only",
    actor: "service_centre",
    description: "Authorised service centre rejected warranty claim citing physical damage to the LCD panel.",
    origin: "extracted",
    confirmation_status: "unreviewed",
    created_at: "2026-11-15T15:00:00Z",
    updated_at: "2026-11-15T15:00:00Z",
  },
];

export const MOCK_ANALYSIS: AnalysisRun = {
  id: "analysis_mock_001",
  case_id: "case_mock_001",
  status: "succeeded",
  model_provider: "groq",
  started_at: "2026-11-16T09:00:00Z",
  completed_at: "2026-11-16T09:00:45Z",
  error_code: null,
  findings: [
    {
      id: "finding_001",
      analysis_run_id: "analysis_mock_001",
      category: "warranty",
      claim_type: "document_fact",
      statement:
        "The purchase invoice confirms the laptop was purchased on 14 March 2026 and is within the stated 1-year warranty period as of the rejection date (15 November 2026).",
      uncertainty: null,
      counterpoints: [],
      created_at: "2026-11-16T09:00:45Z",
    },
    {
      id: "finding_002",
      analysis_run_id: "analysis_mock_001",
      category: "warranty",
      claim_type: "inference",
      statement:
        "The service report attributes the display issue to physical damage. The consumer disputes this. Without an independent technical assessment, the cause of the fault cannot be established from the available documents alone.",
      uncertainty:
        "Physical damage vs manufacturing defect is a disputed question of fact. Consumer Protection Act, 2019 provisions on defective goods may apply if the defect is established as inherent.",
      counterpoints: ["The service centre's assessment attributes fault to physical damage, which is typically excluded from standard warranties."],
      created_at: "2026-11-16T09:00:45Z",
    },
    {
      id: "finding_003",
      analysis_run_id: "analysis_mock_001",
      category: "procedure",
      claim_type: "legal_information",
      statement:
        "Under the Consumer Protection Act, 2019, a consumer may file a complaint before the District Consumer Disputes Redressal Commission for defective goods where the value of goods does not exceed ₹50 lakh.",
      uncertainty:
        "Filing eligibility and jurisdiction depend on specific circumstances. This is informational only — consult a qualified person before filing.",
      counterpoints: [],
      created_at: "2026-11-16T09:00:45Z",
    },
  ],
};

