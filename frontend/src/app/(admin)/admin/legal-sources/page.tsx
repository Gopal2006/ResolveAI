"use client";

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { admin } from "@/lib/api";
import { ApiClientError } from "@/lib/api";
import { useToast } from "@/components/ui/toast";
import { LoadingSpinner } from "@/components/ui/loading-spinner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Select } from "@/components/ui/select";
import {
  AlertCircle,
  BookOpen,
  Plus,
  RefreshCw,
  ExternalLink,
  ChevronDown,
  ChevronUp,
  X,
} from "@/components/icons";
import { formatDate } from "@/lib/utils";
import type { LegalSource, LegalSourceVersion, IngestLegalSourceBody } from "@/types";
import { cn } from "@/lib/utils";

const VERSION_STATUS_OPTIONS = [
  { value: "current", label: "Current" },
  { value: "upcoming", label: "Upcoming" },
  { value: "superseded", label: "Superseded" },
  { value: "withdrawn", label: "Withdrawn" },
];

const SOURCE_TYPE_OPTIONS = [
  { value: "act", label: "Act" },
  { value: "rule", label: "Rule" },
  { value: "regulation", label: "Regulation" },
  { value: "guideline", label: "Guideline" },
  { value: "notification", label: "Notification" },
  { value: "procedural", label: "Procedural" },
];

function versionStatusBadge(status: LegalSourceVersion["status"]) {
  const map: Record<LegalSourceVersion["status"], { label: string; variant: "green" | "blue" | "slate" | "red" }> = {
    current: { label: "Current", variant: "green" },
    upcoming: { label: "Upcoming", variant: "blue" },
    superseded: { label: "Superseded", variant: "slate" },
    withdrawn: { label: "Withdrawn", variant: "red" },
  };
  const { label, variant } = map[status] ?? { label: status, variant: "slate" };
  return <Badge variant={variant}>{label}</Badge>;
}

// ---- Ingest Modal ----

function IngestModal({ onClose }: { onClose: () => void }) {
  const toast = useToast();
  const queryClient = useQueryClient();

  const [form, setForm] = useState<Partial<IngestLegalSourceBody>>({
    source_type: "act",
    status: "current",
    jurisdiction: "India",
  });
  const [errors, setErrors] = useState<Partial<Record<keyof IngestLegalSourceBody, string>>>({});

  const mutation = useMutation({
    mutationFn: (data: IngestLegalSourceBody) => admin.legalSources.ingest(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["admin", "legal-sources"] });
      queryClient.invalidateQueries({ queryKey: ["admin", "overview"] });
      toast.success("Legal source ingested and indexed.");
      onClose();
    },
    onError: (err) => {
      const msg = err instanceof ApiClientError ? err.message : "Ingestion failed.";
      toast.error(msg);
    },
  });

  function validate(): boolean {
    const e: typeof errors = {};
    if (!form.document_identifier?.trim()) e.document_identifier = "Required";
    if (!form.canonical_title?.trim()) e.canonical_title = "Required";
    if (!form.issuing_authority?.trim()) e.issuing_authority = "Required";
    if (!form.canonical_url?.trim()) e.canonical_url = "Required";
    if (!form.version_label?.trim()) e.version_label = "Required";
    if (!form.raw_text?.trim() || form.raw_text.length < 20)
      e.raw_text = "Must be at least 20 characters";
    setErrors(e);
    return Object.keys(e).length === 0;
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!validate()) return;
    mutation.mutate(form as IngestLegalSourceBody);
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-black/40" onClick={onClose} />
      <div className="relative bg-white rounded-xl shadow-xl w-full max-w-2xl max-h-[90vh] flex flex-col">
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-100">
          <h2 className="text-base font-semibold text-slate-900">Ingest Legal Source</h2>
          <button onClick={onClose} className="p-1 text-slate-400 hover:text-slate-700 rounded">
            <X size={18} />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="flex-1 overflow-y-auto px-6 py-4 space-y-4">
          <div className="grid sm:grid-cols-2 gap-4">
            <Input
              label="Document Identifier"
              placeholder="e.g. IN-CCPA-2026-01"
              required
              value={form.document_identifier ?? ""}
              onChange={(e) => setForm((f) => ({ ...f, document_identifier: e.target.value }))}
              error={errors.document_identifier}
            />
            <Input
              label="Version Label"
              placeholder="e.g. 2026-01"
              required
              value={form.version_label ?? ""}
              onChange={(e) => setForm((f) => ({ ...f, version_label: e.target.value }))}
              error={errors.version_label}
            />
          </div>

          <Input
            label="Canonical Title"
            placeholder="Full official title"
            required
            value={form.canonical_title ?? ""}
            onChange={(e) => setForm((f) => ({ ...f, canonical_title: e.target.value }))}
            error={errors.canonical_title}
          />

          <div className="grid sm:grid-cols-2 gap-4">
            <Select
              label="Source Type"
              required
              options={SOURCE_TYPE_OPTIONS}
              value={form.source_type ?? "act"}
              onChange={(e) =>
                setForm((f) => ({ ...f, source_type: e.target.value as IngestLegalSourceBody["source_type"] }))
              }
            />
            <Select
              label="Status"
              options={VERSION_STATUS_OPTIONS}
              value={form.status ?? "current"}
              onChange={(e) =>
                setForm((f) => ({ ...f, status: e.target.value as IngestLegalSourceBody["status"] }))
              }
            />
          </div>

          <div className="grid sm:grid-cols-2 gap-4">
            <Input
              label="Issuing Authority"
              required
              placeholder="e.g. Ministry of Consumer Affairs"
              value={form.issuing_authority ?? ""}
              onChange={(e) => setForm((f) => ({ ...f, issuing_authority: e.target.value }))}
              error={errors.issuing_authority}
            />
            <Input
              label="Jurisdiction"
              placeholder="India"
              value={form.jurisdiction ?? "India"}
              onChange={(e) => setForm((f) => ({ ...f, jurisdiction: e.target.value }))}
            />
          </div>

          <Input
            label="Canonical URL"
            type="url"
            required
            placeholder="https://..."
            value={form.canonical_url ?? ""}
            onChange={(e) => setForm((f) => ({ ...f, canonical_url: e.target.value }))}
            error={errors.canonical_url}
          />

          <div className="grid sm:grid-cols-3 gap-4">
            <Input
              label="Published At"
              type="date"
              value={form.published_at ?? ""}
              onChange={(e) => setForm((f) => ({ ...f, published_at: e.target.value }))}
            />
            <Input
              label="Effective From"
              type="date"
              value={form.effective_from ?? ""}
              onChange={(e) => setForm((f) => ({ ...f, effective_from: e.target.value }))}
            />
            <Input
              label="Effective To"
              type="date"
              value={form.effective_to ?? ""}
              onChange={(e) => setForm((f) => ({ ...f, effective_to: e.target.value }))}
            />
          </div>

          <Textarea
            label="Raw Text"
            required
            rows={8}
            placeholder="Paste the full text of the legal document here (min 20 chars)…"
            value={form.raw_text ?? ""}
            onChange={(e) => setForm((f) => ({ ...f, raw_text: e.target.value }))}
            error={errors.raw_text}
          />

          <Textarea
            label="Review Notes"
            placeholder="Optional curator notes…"
            rows={2}
            value={form.review_notes ?? ""}
            onChange={(e) => setForm((f) => ({ ...f, review_notes: e.target.value }))}
          />
        </form>

        <div className="flex items-center justify-end gap-3 px-6 py-4 border-t border-slate-100">
          <Button variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button
            onClick={(e) => handleSubmit(e as unknown as React.FormEvent)}
            isLoading={mutation.isPending}
          >
            Ingest Source
          </Button>
        </div>
      </div>
    </div>
  );
}

// ---- Source Row ----

function SourceRow({ source }: { source: LegalSource }) {
  const [expanded, setExpanded] = useState(false);
  const toast = useToast();
  const queryClient = useQueryClient();

  const patchMutation = useMutation({
    mutationFn: ({
      versionId,
      data,
    }: {
      versionId: string;
      data: { status: LegalSourceVersion["status"]; review_notes?: string };
    }) => admin.legalSources.updateVersion(source.id, versionId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["admin", "legal-sources"] });
      toast.success("Version status updated.");
    },
    onError: (err) => {
      const msg = err instanceof ApiClientError ? err.message : "Update failed.";
      toast.error(msg);
    },
  });

  return (
    <div className="border border-slate-200 rounded-xl bg-white overflow-hidden">
      <button
        onClick={() => setExpanded((e) => !e)}
        className="w-full flex items-start justify-between gap-3 p-4 text-left hover:bg-slate-50 transition-colors"
      >
        <div className="min-w-0">
          <p className="text-sm font-semibold text-slate-900 truncate">{source.canonical_title}</p>
          <p className="text-xs text-slate-500 mt-0.5">
            {source.document_identifier} · {source.issuing_authority} · {source.jurisdiction}
          </p>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          <Badge variant="slate">{source.source_type}</Badge>
          <span className="text-xs text-slate-400">{source.versions.length} version{source.versions.length !== 1 ? "s" : ""}</span>
          {expanded ? <ChevronUp size={16} className="text-slate-400" /> : <ChevronDown size={16} className="text-slate-400" />}
        </div>
      </button>

      {expanded && (
        <div className="border-t border-slate-100 px-4 pb-4">
          {/* Canonical URL */}
          <a
            href={source.canonical_url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1 text-xs text-[#3730A3] hover:underline mt-3 mb-4"
          >
            <ExternalLink size={12} />
            {source.canonical_url}
          </a>

          {/* Versions */}
          <div className="space-y-3">
            {source.versions.map((v) => (
              <div
                key={v.id}
                className="flex flex-col sm:flex-row sm:items-center gap-3 rounded-lg border border-slate-100 bg-slate-50 p-3"
              >
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="text-xs font-semibold text-slate-700">v{v.version_label}</span>
                    {versionStatusBadge(v.status)}
                  </div>
                  <div className="flex flex-wrap gap-x-4 gap-y-0.5 mt-1 text-xs text-slate-500">
                    {v.published_at && <span>Published {formatDate(v.published_at)}</span>}
                    {v.effective_from && <span>Effective {formatDate(v.effective_from)}</span>}
                    {v.effective_to && <span>→ {formatDate(v.effective_to)}</span>}
                    {v.reviewed_by && <span>Reviewed by {v.reviewed_by}</span>}
                  </div>
                </div>
                <select
                  value={v.status}
                  onChange={(e) =>
                    patchMutation.mutate({
                      versionId: v.id,
                      data: { status: e.target.value as LegalSourceVersion["status"] },
                    })
                  }
                  disabled={patchMutation.isPending}
                  className="text-xs border border-slate-200 rounded-md px-2 py-1.5 bg-white text-slate-700 focus:outline-none focus:ring-2 focus:ring-[#3730A3] disabled:opacity-50 disabled:cursor-not-allowed"
                  aria-label="Change version status"
                >
                  {VERSION_STATUS_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

// ---- Page ----

export default function AdminLegalSourcesPage() {
  const toast = useToast();
  const queryClient = useQueryClient();
  const [showIngest, setShowIngest] = useState(false);

  const { data, isLoading, error } = useQuery({
    queryKey: ["admin", "legal-sources"],
    queryFn: () => admin.legalSources.list(),
  });

  const seedMutation = useMutation({
    mutationFn: () => admin.legalSources.seed(),
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ["admin", "legal-sources"] });
      queryClient.invalidateQueries({ queryKey: ["admin", "overview"] });
      toast.success(`Seeded ${res.seeded_versions} version(s).`);
    },
    onError: (err) => {
      const msg = err instanceof ApiClientError ? err.message : "Seed failed.";
      toast.error(msg);
    },
  });

  const sources = data ?? [];

  return (
    <div className="p-6 lg:p-8 max-w-5xl mx-auto w-full">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900 flex items-center gap-2">
            <BookOpen size={22} className="text-slate-400" />
            Legal Knowledge Base
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Manage the Indian consumer-law corpus used for RAG retrieval.{" "}
            {sources.length > 0 && (
              <span className="font-medium text-slate-700">{sources.length} sources</span>
            )}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            isLoading={seedMutation.isPending}
            onClick={() => seedMutation.mutate()}
          >
            <RefreshCw size={14} />
            Refresh Seed Corpus
          </Button>
          <Button size="sm" onClick={() => setShowIngest(true)}>
            <Plus size={15} />
            Ingest Source
          </Button>
        </div>
      </div>

      {isLoading ? (
        <div className="flex items-center justify-center py-20">
          <LoadingSpinner size="lg" />
        </div>
      ) : error ? (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 flex items-center gap-3">
          <AlertCircle size={18} className="text-red-500" />
          <p className="text-sm text-red-700">Failed to load legal sources.</p>
        </div>
      ) : sources.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-16 text-center">
          <BookOpen size={28} className="text-slate-300 mb-3" />
          <p className="text-sm text-slate-500 mb-4">No legal sources yet.</p>
          <div className="flex gap-2">
            <Button size="sm" onClick={() => setShowIngest(true)}>
              <Plus size={15} />
              Ingest Source
            </Button>
            <Button
              variant="outline"
              size="sm"
              isLoading={seedMutation.isPending}
              onClick={() => seedMutation.mutate()}
            >
              <RefreshCw size={14} />
              Seed Corpus
            </Button>
          </div>
        </div>
      ) : (
        <div className="space-y-3">
          {sources.map((source) => (
            <SourceRow key={source.id} source={source} />
          ))}
        </div>
      )}

      {showIngest && <IngestModal onClose={() => setShowIngest(false)} />}
    </div>
  );
}

