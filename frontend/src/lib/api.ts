// ============================================================
// ResolveAI — Centralised API client
// All API calls go through this module. Never scatter raw
// fetch calls across components.
// ============================================================

const API_BASE = (
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "/api/v1"
).replace(/\/+$/, "");
const USE_MOCKS = process.env.NEXT_PUBLIC_USE_MOCKS === "true";
const TOKEN_STORAGE_KEY = "resolveai_access_token";

function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  try {
    return window.sessionStorage.getItem(TOKEN_STORAGE_KEY);
  } catch {
    return null;
  }
}

function setStoredToken(token: string | null): void {
  if (typeof window === "undefined") return;
  try {
    if (token) {
      window.sessionStorage.setItem(TOKEN_STORAGE_KEY, token);
    } else {
      window.sessionStorage.removeItem(TOKEN_STORAGE_KEY);
    }
  } catch {
    // ignore storage errors
  }
}

export class ApiClientError extends Error {
  constructor(
    public readonly code: string,
    message: string,
    public readonly statusCode: number,
    public readonly requestId?: string,
  ) {
    super(message);
    this.name = "ApiClientError";
  }
}

type RequestOptions = {
  method?: "GET" | "POST" | "PATCH" | "PUT" | "DELETE";
  body?: unknown;
  headers?: Record<string, string>;
};

const DEFAULT_TIMEOUT_MS = 30_000;

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = "GET", body, headers = {} } = options;

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), DEFAULT_TIMEOUT_MS);

  const token = getStoredToken();
  const init: RequestInit = {
    method,
    credentials: "include", // send session cookie
    signal: controller.signal,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...headers,
    },
  };

  if (body !== undefined) {
    init.body = JSON.stringify(body);
  }

  const url = `${API_BASE}${path}`;
  let response: Response;
  try {
    response = await fetch(url, init);
  } catch (err) {
    clearTimeout(timeoutId);
    if (err instanceof DOMException && err.name === "AbortError") {
      throw new ApiClientError(
        "REQUEST_TIMEOUT",
        "The request timed out. Please check your connection and try again.",
        408,
      );
    }
    throw new ApiClientError(
      "SERVICE_UNAVAILABLE",
      "Unable to reach the server. Please check your connection or try again shortly.",
      503,
    );
  } finally {
    clearTimeout(timeoutId);
  }

  if (!response.ok) {
    let code = "UNKNOWN_ERROR";
    let message = `Request failed with status ${response.status}`;
    let requestId: string | undefined;

    try {
      const errorData = await response.json();
      if (errorData?.error) {
        code = errorData.error.code ?? code;
        message = errorData.error.message ?? message;
        requestId = errorData.error.request_id;
      }
    } catch {
      // non-JSON error body
    }

    if (
      response.status === 401 &&
      typeof window !== "undefined" &&
      !path.startsWith("/auth/login") &&
      !path.startsWith("/auth/me")
    ) {
      setStoredToken(null);
      window.dispatchEvent(new CustomEvent("auth:expired"));
    }

    throw new ApiClientError(code, message, response.status, requestId);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}

// ---- Auth ----

export const auth = {
  register: async (data: { email: string; password: string; display_name?: string }) => {
    const res = await request<{
      user: { id: string; email: string; display_name: string };
      access_token?: string;
    }>("/auth/register", { method: "POST", body: data });
    if (res.access_token) setStoredToken(res.access_token);
    return res;
  },

  login: async (data: { email: string; password: string }) => {
    const res = await request<{
      user: { id: string; email: string; display_name: string; role: "consumer" | "admin" };
      access_token?: string;
    }>("/auth/login", { method: "POST", body: data });
    if (res.access_token) setStoredToken(res.access_token);
    return res;
  },

  logout: async () => {
    try {
      await request<void>("/auth/logout", { method: "POST" });
    } finally {
      setStoredToken(null);
    }
  },

  me: () =>
    request<{ id: string; email: string; display_name: string; role: "consumer" | "admin"; status: string }>(
      "/auth/me",
    ),
};

// ---- Cases ----

import type {
  Case,
  PaginatedResponse,
  Document,
  ExtractedFact,
  CaseEvent,
  AnalysisRun,
  Draft,
  UploadIntent,
  JobStatus,
  AdminUser,
  AdminOverviewResponse,
  LegalSource,
  LegalSourceVersion,
  AdminJob,
  AdminAuditEvent,
  IngestLegalSourceBody,
} from "@/types";

export const cases = {
  list: (params?: { status?: string; updated_after?: string }) => {
    const qs = params
      ? "?" + new URLSearchParams(params as Record<string, string>).toString()
      : "";
    return request<PaginatedResponse<Case>>(`/cases${qs}`);
  },

  get: (caseId: string) => request<Case>(`/cases/${caseId}`),

  create: (data: Partial<Case>) =>
    request<Case>("/cases", { method: "POST", body: data }),

  update: (caseId: string, data: Partial<Case>) =>
    request<Case>(`/cases/${caseId}`, { method: "PATCH", body: data }),

  delete: (caseId: string) =>
    request<{ job_id: string }>(`/cases/${caseId}`, { method: "DELETE" }),
};

// ---- Documents ----

export const documents = {
  list: (caseId: string) =>
    request<Document[]>(`/cases/${caseId}/documents`),

  get: (caseId: string, documentId: string) =>
    request<Document>(`/cases/${caseId}/documents/${documentId}`),

  createUploadIntent: (
    caseId: string,
    data: { filename: string; content_type: string; size_bytes: number },
  ) =>
    request<UploadIntent>(`/cases/${caseId}/documents/upload-intents`, {
      method: "POST",
      body: data,
    }),

  completeUpload: (caseId: string, documentId: string) =>
    request<Document>(`/cases/${caseId}/documents/${documentId}/complete`, {
      method: "POST",
    }),

  delete: (caseId: string, documentId: string) =>
    request<void>(`/cases/${caseId}/documents/${documentId}`, {
      method: "DELETE",
    }),

  uploadToSignedUrl: async (
    uploadUrl: string,
    file: File,
    requiredHeaders: Record<string, string>,
  ): Promise<void> => {
    const response = await fetch(uploadUrl, {
      method: "PUT",
      body: file,
      headers: {
        "Content-Type": file.type,
        ...requiredHeaders,
      },
    });
    if (!response.ok) {
      throw new ApiClientError(
        "UPLOAD_FAILED",
        "File upload to storage failed",
        response.status,
      );
    }
  },
};

// ---- Facts ----

export const facts = {
  list: (caseId: string) =>
    request<ExtractedFact[]>(`/cases/${caseId}/facts`),

  review: (
    caseId: string,
    factId: string,
    data: { review_status: string; value?: string; correction_note?: string },
  ) =>
    request<ExtractedFact>(`/cases/${caseId}/facts/${factId}`, {
      method: "PATCH",
      body: data,
    }),
};

// ---- Timeline ----

export const timeline = {
  get: (caseId: string) =>
    request<CaseEvent[]>(`/cases/${caseId}/timeline`),

  createEvent: (caseId: string, data: Partial<CaseEvent>) =>
    request<CaseEvent>(`/cases/${caseId}/events`, { method: "POST", body: data }),

  updateEvent: (caseId: string, eventId: string, data: Partial<CaseEvent>) =>
    request<CaseEvent>(`/cases/${caseId}/events/${eventId}`, {
      method: "PATCH",
      body: data,
    }),
};

// ---- Analysis ----

export const analysis = {
  list: (caseId: string) =>
    request<AnalysisRun[]>(`/cases/${caseId}/analyses`),

  start: (
    caseId: string,
    data: { analysis_type: string; include_draft?: boolean; language?: string },
  ) =>
    request<{ analysis_id: string; status: string; status_url: string }>(
      `/cases/${caseId}/analyses`,
      { method: "POST", body: data },
    ),

  get: (caseId: string, analysisId: string) =>
    request<AnalysisRun>(`/cases/${caseId}/analyses/${analysisId}`),

  getCitation: (caseId: string, analysisId: string, citationId: string) =>
    request<unknown>(
      `/cases/${caseId}/analyses/${analysisId}/citations/${citationId}`,
    ),
};

// ---- Drafts ----

export const drafts = {
  list: (caseId: string) =>
    request<Draft[]>(`/cases/${caseId}/drafts`),

  create: (
    caseId: string,
    data: { draft_type: string; analysis_id: string; tone?: string; language?: string },
  ) => request<Draft>(`/cases/${caseId}/drafts`, { method: "POST", body: data }),

  update: (caseId: string, draftId: string, data: { body: string }) =>
    request<Draft>(`/cases/${caseId}/drafts/${draftId}`, {
      method: "PATCH",
      body: data,
    }),
};

// ---- Exports ----

export const exports = {
  create: (
    caseId: string,
    data: { type: "case_summary" | "evidence_index" | "complaint_preparation_pack" },
  ) =>
    request<JobStatus>(`/cases/${caseId}/exports`, { method: "POST", body: data }),

  get: (caseId: string, exportId: string) =>
    request<JobStatus & { download_url?: string }>(
      `/cases/${caseId}/exports/${exportId}`,
    ),
};

// ---- Admin ----

export const admin = {
  overview: () => request<AdminOverviewResponse>("/admin/overview"),

  users: {
    list: (params?: {
      page?: number;
      per_page?: number;
      role?: "consumer" | "admin";
      status?: "active" | "disabled";
      search?: string;
    }) => {
      const qs = params
        ? "?" + new URLSearchParams(
            Object.fromEntries(
              Object.entries(params)
                .filter(([, v]) => v !== undefined && v !== "")
                .map(([k, v]) => [k, String(v)])
            )
          ).toString()
        : "";
      return request<PaginatedResponse<AdminUser>>(`/admin/users${qs}`);
    },
    update: (userId: string, data: { role?: "consumer" | "admin"; status?: "active" | "disabled" }) =>
      request<AdminUser>(`/admin/users/${userId}`, { method: "PATCH", body: data }),
  },

  legalSources: {
    list: () => request<LegalSource[]>("/admin/legal-sources"),
    ingest: (data: IngestLegalSourceBody) =>
      request<LegalSourceVersion>("/admin/legal-sources", { method: "POST", body: data }),
    seed: () =>
      request<{ seeded_versions: number }>("/admin/legal-sources/seed", { method: "POST" }),
    updateVersion: (
      sourceId: string,
      versionId: string,
      data: { status: "current" | "upcoming" | "superseded" | "withdrawn"; review_notes?: string },
    ) =>
      request<LegalSourceVersion>(
        `/admin/legal-sources/${sourceId}/versions/${versionId}`,
        { method: "PATCH", body: data },
      ),
  },

  jobs: {
    list: (params?: {
      page?: number;
      per_page?: number;
      status?: "queued" | "running" | "succeeded" | "failed";
      job_type?: string;
    }) => {
      const qs = params
        ? "?" + new URLSearchParams(
            Object.fromEntries(
              Object.entries(params)
                .filter(([, v]) => v !== undefined && v !== "")
                .map(([k, v]) => [k, String(v)])
            )
          ).toString()
        : "";
      return request<PaginatedResponse<AdminJob>>(`/admin/jobs${qs}`);
    },
    retry: (jobId: string) =>
      request<AdminJob>(`/admin/jobs/${jobId}/retry`, { method: "POST" }),
  },

  auditEvents: {
    list: (params?: {
      page?: number;
      per_page?: number;
      action?: string;
      actor_user_id?: string;
      target_type?: string;
    }) => {
      const qs = params
        ? "?" + new URLSearchParams(
            Object.fromEntries(
              Object.entries(params)
                .filter(([, v]) => v !== undefined && v !== "")
                .map(([k, v]) => [k, String(v)])
            )
          ).toString()
        : "";
      return request<PaginatedResponse<AdminAuditEvent>>(`/admin/audit-events${qs}`);
    },
  },
};

export { USE_MOCKS };

