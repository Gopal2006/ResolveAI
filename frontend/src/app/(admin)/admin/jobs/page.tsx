"use client";

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { admin } from "@/lib/api";
import { ApiClientError } from "@/lib/api";
import { useToast } from "@/components/ui/toast";
import { LoadingSpinner } from "@/components/ui/loading-spinner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { AlertCircle, Briefcase, RotateCcw, ChevronLeft, ChevronRight } from "@/components/icons";
import { formatDate } from "@/lib/utils";
import type { AdminJob } from "@/types";
import { cn } from "@/lib/utils";

const PER_PAGE = 20;

const JOB_TYPE_OPTIONS = [
  { value: "", label: "All types" },
  { value: "document_extraction", label: "Document extraction" },
  { value: "case_analysis", label: "Case analysis" },
  { value: "export_generation", label: "Export generation" },
  { value: "document_deletion", label: "Document deletion" },
  { value: "case_deletion", label: "Case deletion" },
];

function jobStatusBadge(status: AdminJob["status"]) {
  const map: Record<AdminJob["status"], { label: string; variant: "blue" | "green" | "slate" | "red" }> = {
    queued: { label: "Queued", variant: "slate" },
    running: { label: "Running", variant: "blue" },
    succeeded: { label: "Succeeded", variant: "green" },
    failed: { label: "Failed", variant: "red" },
  };
  const { label, variant } = map[status] ?? { label: status, variant: "slate" };
  return <Badge variant={variant}>{label}</Badge>;
}

function formatJobType(type: string): string {
  return type.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

function ProgressBar({ completed, total }: { completed: number | null; total: number | null }) {
  if (completed === null || total === null || total === 0) return null;
  const pct = Math.round((completed / total) * 100);
  return (
    <div className="flex items-center gap-2 mt-1">
      <div className="flex-1 h-1.5 bg-slate-100 rounded-full overflow-hidden">
        <div className="h-full bg-[#3730A3] rounded-full" style={{ width: `${pct}%` }} />
      </div>
      <span className="text-xs text-slate-400 shrink-0">{pct}%</span>
    </div>
  );
}

export default function AdminJobsPage() {
  const toast = useToast();
  const queryClient = useQueryClient();

  const [page, setPage] = useState(1);
  const [statusFilter, setStatusFilter] = useState<"" | "queued" | "running" | "succeeded" | "failed">("");
  const [typeFilter, setTypeFilter] = useState("");
  const [retryingId, setRetryingId] = useState<string | null>(null);

  const { data, isLoading, error } = useQuery({
    queryKey: ["admin", "jobs", page, statusFilter, typeFilter],
    queryFn: () =>
      admin.jobs.list({
        page,
        per_page: PER_PAGE,
        status: statusFilter || undefined,
        job_type: typeFilter || undefined,
      }),
    refetchInterval: 15_000,
  });

  const retryMutation = useMutation({
    mutationFn: (jobId: string) => admin.jobs.retry(jobId),
    onMutate: (jobId) => setRetryingId(jobId),
    onSettled: () => setRetryingId(null),
    onSuccess: (job) => {
      queryClient.invalidateQueries({ queryKey: ["admin", "jobs"] });
      queryClient.invalidateQueries({ queryKey: ["admin", "overview"] });
      toast.success(`Job ${job.id.slice(0, 8)}… re-queued.`);
    },
    onError: (err) => {
      const msg = err instanceof ApiClientError ? err.message : "Retry failed.";
      toast.error(msg);
    },
  });

  const jobs = data?.items ?? [];
  const total = data?.total ?? 0;
  const totalPages = Math.max(1, Math.ceil(total / PER_PAGE));

  return (
    <div className="p-6 lg:p-8 max-w-6xl mx-auto w-full">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900 flex items-center gap-2">
            <Briefcase size={22} className="text-slate-400" />
            Background Jobs
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Monitor and retry failed worker jobs. Auto-refreshes every 15 s.
            {total > 0 && <span className="font-medium text-slate-700"> {total} total</span>}
          </p>
        </div>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-3 mb-5">
        <select
          value={statusFilter}
          onChange={(e) => { setStatusFilter(e.target.value as typeof statusFilter); setPage(1); }}
          className="h-10 rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-700 focus:outline-none focus:ring-2 focus:ring-[#3730A3]"
        >
          <option value="">All statuses</option>
          <option value="queued">Queued</option>
          <option value="running">Running</option>
          <option value="succeeded">Succeeded</option>
          <option value="failed">Failed</option>
        </select>
        <select
          value={typeFilter}
          onChange={(e) => { setTypeFilter(e.target.value); setPage(1); }}
          className="h-10 rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-700 focus:outline-none focus:ring-2 focus:ring-[#3730A3]"
        >
          {JOB_TYPE_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
      </div>

      {/* Table */}
      <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
        {isLoading ? (
          <div className="flex items-center justify-center py-20">
            <LoadingSpinner size="lg" />
          </div>
        ) : error ? (
          <div className="p-6 flex items-center gap-3">
            <AlertCircle size={18} className="text-red-500 shrink-0" />
            <p className="text-sm text-red-700">Failed to load jobs. Please try again.</p>
          </div>
        ) : jobs.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-16 text-center">
            <Briefcase size={28} className="text-slate-300 mb-3" />
            <p className="text-sm text-slate-500">No jobs match your filters.</p>
          </div>
        ) : (
          <table className="w-full text-left">
            <thead>
              <tr className="border-b border-slate-100 bg-slate-50">
                <th className="py-3 pl-4 pr-3 text-xs font-semibold text-slate-500 uppercase tracking-wide">ID</th>
                <th className="py-3 px-3 text-xs font-semibold text-slate-500 uppercase tracking-wide">Type</th>
                <th className="py-3 px-3 text-xs font-semibold text-slate-500 uppercase tracking-wide text-center">Status</th>
                <th className="py-3 px-3 text-xs font-semibold text-slate-500 uppercase tracking-wide text-center hidden sm:table-cell">Retries</th>
                <th className="py-3 px-3 text-xs font-semibold text-slate-500 uppercase tracking-wide hidden lg:table-cell">Updated</th>
                <th className="py-3 pl-3 pr-4 text-xs font-semibold text-slate-500 uppercase tracking-wide text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {jobs.map((job) => (
                <tr key={job.id} className={cn("border-b border-slate-100 last:border-0", job.status === "failed" && "bg-red-50/40")}>
                  <td className="py-3 pl-4 pr-3">
                    <span className="text-xs font-mono text-slate-500">{job.id.slice(0, 8)}…</span>
                    {job.case_id && (
                      <p className="text-[10px] text-slate-400 mt-0.5">case {job.case_id.slice(0, 8)}…</p>
                    )}
                  </td>
                  <td className="py-3 px-3">
                    <p className="text-sm text-slate-700">{formatJobType(job.job_type)}</p>
                    <ProgressBar completed={job.completed_units} total={job.total_units} />
                    {job.error && (
                      <p className="text-xs text-red-600 mt-1 max-w-xs truncate" title={job.error}>
                        {job.error}
                      </p>
                    )}
                  </td>
                  <td className="py-3 px-3 text-center">{jobStatusBadge(job.status)}</td>
                  <td className="py-3 px-3 text-center text-sm text-slate-600 hidden sm:table-cell">{job.retry_count}</td>
                  <td className="py-3 px-3 text-sm text-slate-500 hidden lg:table-cell">{formatDate(job.updated_at)}</td>
                  <td className="py-3 pl-3 pr-4 text-right">
                    {job.status === "failed" && (
                      retryingId === job.id ? (
                        <LoadingSpinner size="sm" />
                      ) : (
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => retryMutation.mutate(job.id)}
                          className="text-xs"
                        >
                          <RotateCcw size={13} />
                          Retry
                        </Button>
                      )
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between mt-4">
          <p className="text-sm text-slate-500">
            Page {page} of {totalPages} · {total} jobs
          </p>
          <div className="flex items-center gap-2">
            <Button variant="outline" size="sm" onClick={() => setPage((p) => Math.max(1, p - 1))} disabled={page === 1}>
              <ChevronLeft size={15} />
              Prev
            </Button>
            <Button variant="outline" size="sm" onClick={() => setPage((p) => Math.min(totalPages, p + 1))} disabled={page === totalPages}>
              Next
              <ChevronRight size={15} />
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}

