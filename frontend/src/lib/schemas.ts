// ============================================================
// ResolveAI — Zod validation schemas (frontend)
// ============================================================
import { z } from "zod";

export const registerSchema = z
  .object({
    display_name: z
      .string()
      .min(2, "Name must be at least 2 characters")
      .max(80, "Name must be under 80 characters"),
    email: z.string().email("Please enter a valid email address"),
    password: z
      .string()
      .min(8, "Password must be at least 8 characters")
      .regex(/[A-Z]/, "Password must contain at least one uppercase letter")
      .regex(/[0-9]/, "Password must contain at least one number"),
    confirm_password: z.string(),
  })
  .refine((d) => d.password === d.confirm_password, {
    message: "Passwords do not match",
    path: ["confirm_password"],
  });

export const loginSchema = z.object({
  email: z.string().email("Please enter a valid email address"),
  password: z.string().min(1, "Password is required"),
});

export const caseCreateSchema = z.object({
  title: z
    .string()
    .min(5, "Please provide a brief title (at least 5 characters)")
    .max(200),
  category: z.string().min(1, "Please select a category"),
  product_or_service: z.string().min(2, "Please describe the product or service"),
  model_or_identifier: z.string().optional(),
  seller_name: z.string().optional(),
  manufacturer_name: z.string().optional(),
  purchase_date: z.string().optional(),
  location_state: z.string().optional(),
  location_city: z.string().optional(),
  issue_summary: z
    .string()
    .min(20, "Please describe the issue in at least 20 characters")
    .max(2000),
  requested_outcome: z.enum([
    "repair_or_replacement",
    "refund",
    "service_completion",
    "explanation",
    "other",
  ]),
});

export const factCorrectionSchema = z.object({
  review_status: z.enum(["confirmed", "corrected", "rejected"]),
  value: z.string().optional(),
  correction_note: z.string().optional(),
});

export const eventCreateSchema = z.object({
  event_type: z.string().min(1, "Please select an event type"),
  description: z.string().min(5, "Please describe the event"),
  event_at: z.string().optional(),
  actor: z.string().min(1, "Please identify who was involved"),
});

export const draftCreateSchema = z.object({
  draft_type: z.string().min(1, "Please select a draft type"),
  analysis_id: z.string().min(1),
  tone: z.enum(["clear_and_firm", "polite", "formal"]).default("clear_and_firm"),
  language: z.string().default("en"),
});

export type RegisterFormData = z.infer<typeof registerSchema>;
export type LoginFormData = z.infer<typeof loginSchema>;
export type CaseCreateFormData = z.infer<typeof caseCreateSchema>;
export type FactCorrectionFormData = z.infer<typeof factCorrectionSchema>;
export type EventCreateFormData = z.infer<typeof eventCreateSchema>;
export type DraftCreateFormData = z.infer<typeof draftCreateSchema>;

