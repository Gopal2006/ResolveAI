"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { admin } from "@/lib/api";
import { LoadingSpinner } from "@/components/ui/loading-spinner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { AlertCircle, ShieldCheck, ChevronLeft, ChevronRight, ChevronDown, ChevronUp } from "@/components/icons";
import { formatDate } from "@/lib/utils";
import type { AdminAuditEvent } from "@/types";
import { cn } from "@/lib/utils";

const PER_PAGE = 30;

function outcomeBadge(outcome: string) {
  if (outcome === "success" || outcome === "ok") return <Badge variant="green">Success</Badge>;
  if (outcome.includes("fail") || outcome.includes("error")) return <Badge variant="red">{outcome}</Badge>;
  return <Badge variant="slate">{outcome}</Badge>;
}

function ActionLabel({ action }: { action: string }) {
  const parts = action.split(".");
  return (
    <span className="font-mono text-xs">
      {parts.map((p, i) => (
        <span key={i}>
          {i > 0 && <span className="text-slate-300">.</span>}
          <span className={i === parts.length - 1 ? "text-slate-800 font-semibold" : "text-slate-500"}>
            {p}
          </span>
        </span>
      ))}
    </span>
  );
}

function AuditRow({ event }: { event: AdminAuditEvent }) {
  const [expanded, setExpanded] = useState(false);
  const hasMetadata = event.metadata && Object.keys(event.metadata).length > 0;

  return (
    <>
      <tr
        className={cn(
          "border-b border-slate-100 last:border-0",
          hasMetadata && "cursor-pointer hover:bg-slate-50",
        )}
        onClick={() => hasMetadata && setExpanded((e) => !e)}
      >
        <td className="py-3 pl-4 pr-3 text-xs text-slate-500 font-mono whitespace-nowrap">
          {new Date(event.created_at).toLocaleString("en-IN", { dateStyle: "short", timeStyle: "short" })}
        </td>
        <td className="py-3 px-3">
          <ActionLabel action={event.action} />
        </td>
        <td className="py-3 px-3 hidden md:table-cell">
          <div className="flex flex-col gap-0.5">
            <span className="text-xs text-slate-700">{event.target_type}</span>
            <span className="text-[10px] text-slate-400 font-mono">{event.target_id.slice(0, 12)}…</span>
          </div>
        </td>
        <td className="py-3 px-3 text-center">{outcomeBadge(event.outcome)}</td>
        <td className="py-3 px-3 hidden lg:table-cell">
          {event.actor_user_id ? (
            <span className="text-xs text-slate-500 font-mono">{event.actor_user_id.slice(0, 8)}…</span>
          ) : (
            <span className="text-xs text-slate-300">—</span>
          )}
        </td>
        <td className="py-3 pl-3 pr-4 text-right">
          {hasMetadata && (
            <span className="text-slate-400">
              {expanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
            </span>
          )}
        </td>
      </tr>
      {expanded && hasMetadata && (
        <tr className="border-b border-slate-100 bg-slate-50">
          <td colSpan={6} className="pl-4 pr-4 pb-3 pt-1">
            <pre className="text-xs text-slate-600 font-mono whitespace-pre-wrap break-all bg-white border border-slate-100 rounded-lg p-3 max-h-48 overflow-y-auto">
              {JSON.stringify(event.metadata, null, 2)}
            </pre>
          </td>
        </tr>
      )}
    </>
  );
}

export default function AdminAuditPage() {
  const [page, setPage] = useState(1);
  const [actionFilter, setActionFilter] = useState("");
  const [debouncedAction, setDebouncedAction] = useState("");
  const [actorFilter, setActorFilter] = useState("");
  const [debouncedActor, setDebouncedActor] = useState("");
  const [targetTypeFilter, setTargetTypeFilter] = useState("");

  function handleActionInput(val: string) {
    setActionFilter(val);
    setTimeout(() => { setDebouncedAction(val); setPage(1); }, 400);
  }
  function handleActorInput(val: string) {
    setActorFilter(val);
    setTimeout(() => { setDebouncedActor(val); setPage(1); }, 400);
  }

  const { data, isLoading, error } = useQuery({
    queryKey: ["admin", "audit-events", page, debouncedAction, debouncedActor, targetTypeFilter],
    queryFn: () =>
      admin.auditEvents.list({
        page,
        per_page: PER_PAGE,
        action: debouncedAction || undefined,
        actor_user_id: debouncedActor || undefined,
        target_type: targetTypeFilter || undefined,
      }),
  });

  const events = data?.items ?? [];
  const total = data?.total ?? 0;
  const totalPages = Math.max(1, Math.ceil(total / PER_PAGE));

  return (
    <div className="p-6 lg:p-8 max-w-6xl mx-auto w-full">
      {/* Header */}
      <div className="mb-6">
        <h1 className="text-2xl font-semibold text-slate-900 flex items-center gap-2">
          <ShieldCheck size={22} className="text-slate-400" />
          Audit Log
        </h1>
        <p className="text-sm text-slate-500 mt-1">
          Immutable record of all admin and system actions.
          {total > 0 && <span className="font-medium text-slate-700"> {total} events</span>}
        </p>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-3 mb-5">
        <input
          type="text"
          value={actionFilter}
          onChange={(e) => handleActionInput(e.target.value)}
          placeholder="Filter by action (e.g. admin.user_updated)…"
          className="flex-1 min-w-48 h-10 rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-[#3730A3] focus:border-[#3730A3] font-mono"
        />
        <input
          type="text"
          value={actorFilter}
          onChange={(e) => handleActorInput(e.target.value)}
          placeholder="Actor user ID…"
          className="h-10 w-52 rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-[#3730A3] font-mono"
        />
        <input
          type="text"
          value={targetTypeFilter}
          onChange={(e) => { setTargetTypeFilter(e.target.value); setPage(1); }}
          placeholder="Target type…"
          className="h-10 w-36 rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-[#3730A3]"
        />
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
            <p className="text-sm text-red-700">Failed to load audit events.</p>
          </div>
        ) : events.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-16 text-center">
            <ShieldCheck size={28} className="text-slate-300 mb-3" />
            <p className="text-sm text-slate-500">No events match your filters.</p>
          </div>
        ) : (
          <table className="w-full text-left">
            <thead>
              <tr className="border-b border-slate-100 bg-slate-50">
                <th className="py-3 pl-4 pr-3 text-xs font-semibold text-slate-500 uppercase tracking-wide whitespace-nowrap">
                  Time
                </th>
                <th className="py-3 px-3 text-xs font-semibold text-slate-500 uppercase tracking-wide">
                  Action
                </th>
                <th className="py-3 px-3 text-xs font-semibold text-slate-500 uppercase tracking-wide hidden md:table-cell">
                  Target
                </th>
                <th className="py-3 px-3 text-xs font-semibold text-slate-500 uppercase tracking-wide text-center">
                  Outcome
                </th>
                <th className="py-3 px-3 text-xs font-semibold text-slate-500 uppercase tracking-wide hidden lg:table-cell">
                  Actor
                </th>
                <th className="py-3 pl-3 pr-4" />
              </tr>
            </thead>
            <tbody>
              {events.map((event) => (
                <AuditRow key={event.id} event={event} />
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between mt-4">
          <p className="text-sm text-slate-500">
            Page {page} of {totalPages} · {total} events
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

