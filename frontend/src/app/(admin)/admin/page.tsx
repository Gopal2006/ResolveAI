"use client";

import { useQuery } from "@tanstack/react-query";
import { admin } from "@/lib/api";
import { LoadingSpinner } from "@/components/ui/loading-spinner";
import { AlertCircle, Users, FolderOpen, FileText, Sparkles, Briefcase, Database } from "@/components/icons";
import type { AdminOverviewResponse } from "@/types";
import Link from "next/link";
import { cn } from "@/lib/utils";

function KpiCard({
  label,
  value,
  sub,
  className,
  href,
}: {
  label: string;
  value: number | string;
  sub?: string;
  className?: string;
  href?: string;
}) {
  const inner = (
    <div
      className={cn(
        "rounded-xl border border-slate-200 bg-white p-5",
        href && "hover:border-[#3730A3]/30 hover:shadow-sm transition-all cursor-pointer",
        className,
      )}
    >
      <p className="text-xs font-medium text-slate-500 uppercase tracking-wide mb-1">{label}</p>
      <p className="text-3xl font-bold text-slate-900">{value}</p>
      {sub && <p className="text-xs text-slate-400 mt-1">{sub}</p>}
    </div>
  );
  if (href) return <Link href={href}>{inner}</Link>;
  return inner;
}

function SectionHeader({ icon: Icon, label }: { icon: React.ComponentType<{ size?: number; className?: string }>; label: string }) {
  return (
    <div className="flex items-center gap-2 mb-4">
      <Icon size={15} className="text-slate-400" />
      <h2 className="text-sm font-semibold text-slate-700">{label}</h2>
    </div>
  );
}

function StatusBar({ items }: { items: { label: string; value: number; color: string }[] }) {
  const total = items.reduce((s, i) => s + i.value, 0);
  if (total === 0) return <p className="text-sm text-slate-400">No data</p>;
  return (
    <div className="space-y-2">
      {items.map((item) => (
        <div key={item.label} className="flex items-center gap-3">
          <span className="w-24 text-xs text-slate-500 shrink-0">{item.label}</span>
          <div className="flex-1 h-2 bg-slate-100 rounded-full overflow-hidden">
            <div
              className={cn("h-full rounded-full", item.color)}
              style={{ width: `${Math.round((item.value / total) * 100)}%` }}
            />
          </div>
          <span className="text-xs font-medium text-slate-700 w-8 text-right">{item.value}</span>
        </div>
      ))}
    </div>
  );
}

export default function AdminOverviewPage() {
  const { data, isLoading, error } = useQuery<AdminOverviewResponse>({
    queryKey: ["admin", "overview"],
    queryFn: () => admin.overview(),
    refetchInterval: 60_000,
  });

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <LoadingSpinner size="lg" />
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="p-6 lg:p-8">
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 flex items-center gap-3">
          <AlertCircle size={18} className="text-red-500" />
          <p className="text-sm text-red-700">Failed to load overview. Please refresh.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="p-6 lg:p-8 max-w-6xl mx-auto w-full">
      {/* Page header */}
      <div className="mb-8">
        <h1 className="text-2xl font-semibold text-slate-900">Platform Overview</h1>
        <p className="text-sm text-slate-500 mt-1">Aggregate health across users, cases, jobs, and the legal corpus.</p>
      </div>

      {/* Users */}
      <section className="mb-8">
        <SectionHeader icon={Users} label="Users" />
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
          <KpiCard label="Total" value={data.users.total} href="/admin/users" />
          <KpiCard label="Active" value={data.users.active} sub="users" />
          <KpiCard label="Disabled" value={data.users.disabled} />
          <KpiCard label="Admins" value={data.users.admins} href="/admin/users?role=admin" />
          <KpiCard label="Consumers" value={data.users.consumers} href="/admin/users?role=consumer" />
        </div>
      </section>

      {/* Cases */}
      <section className="mb-8">
        <SectionHeader icon={FolderOpen} label="Cases" />
        <div className="grid sm:grid-cols-2 gap-4">
          <div className="rounded-xl border border-slate-200 bg-white p-5">
            <div className="flex items-center justify-between mb-4">
              <span className="text-xs font-medium text-slate-500 uppercase tracking-wide">By status</span>
              <span className="text-sm font-bold text-slate-900">{data.cases.total} total</span>
            </div>
            <StatusBar
              items={[
                { label: "Active", value: data.cases.active, color: "bg-blue-500" },
                { label: "Waiting", value: data.cases.waiting, color: "bg-amber-400" },
                { label: "Draft", value: data.cases.draft, color: "bg-slate-300" },
                { label: "Resolved", value: data.cases.resolved, color: "bg-green-500" },
                { label: "Closed", value: data.cases.closed, color: "bg-slate-400" },
                { label: "Archived", value: data.cases.archived, color: "bg-slate-200" },
              ]}
            />
          </div>

          {/* Documents + Analyses side-by-side */}
          <div className="grid grid-rows-2 gap-3">
            <div className="rounded-xl border border-slate-200 bg-white p-4">
              <div className="flex items-center gap-2 mb-2">
                <FileText size={14} className="text-slate-400" />
                <span className="text-xs font-medium text-slate-500 uppercase tracking-wide">Documents</span>
                <span className="ml-auto text-sm font-bold text-slate-900">{data.documents.total}</span>
              </div>
              <div className="flex gap-3 text-xs">
                <span className="text-green-600 font-medium">{data.documents.ready} ready</span>
                <span className="text-amber-500">{data.documents.processing} processing</span>
                {data.documents.failed > 0 && (
                  <span className="text-red-600 font-medium">{data.documents.failed} failed</span>
                )}
              </div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4">
              <div className="flex items-center gap-2 mb-2">
                <Sparkles size={14} className="text-slate-400" />
                <span className="text-xs font-medium text-slate-500 uppercase tracking-wide">Analyses</span>
                <span className="ml-auto text-sm font-bold text-slate-900">{data.analyses.total}</span>
              </div>
              <div className="flex gap-3 text-xs">
                <span className="text-green-600 font-medium">{data.analyses.succeeded} succeeded</span>
                <span className="text-amber-500">{data.analyses.queued_or_running} running</span>
                {data.analyses.failed > 0 && (
                  <span className="text-red-600 font-medium">{data.analyses.failed} failed</span>
                )}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Jobs + Legal Sources */}
      <section className="grid sm:grid-cols-2 gap-4">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="flex items-center gap-2 mb-4">
            <Briefcase size={15} className="text-slate-400" />
            <span className="text-xs font-medium text-slate-500 uppercase tracking-wide">Background Jobs</span>
            {data.jobs.failed > 0 && (
              <Link
                href="/admin/jobs?status=failed"
                className="ml-auto text-xs font-semibold text-red-600 hover:underline"
              >
                {data.jobs.failed} failed →
              </Link>
            )}
          </div>
          <StatusBar
            items={[
              { label: "Queued", value: data.jobs.queued, color: "bg-slate-300" },
              { label: "Running", value: data.jobs.running, color: "bg-blue-400" },
              { label: "Succeeded", value: data.jobs.succeeded, color: "bg-green-500" },
              { label: "Failed", value: data.jobs.failed, color: "bg-red-500" },
            ]}
          />
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="flex items-center gap-2 mb-4">
            <Database size={15} className="text-slate-400" />
            <span className="text-xs font-medium text-slate-500 uppercase tracking-wide">Legal Corpus</span>
            <Link href="/admin/legal-sources" className="ml-auto text-xs text-[#3730A3] hover:underline font-medium">
              Manage →
            </Link>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <p className="text-2xl font-bold text-slate-900">{data.legal_sources.sources_count}</p>
              <p className="text-xs text-slate-500">Sources</p>
            </div>
            <div>
              <p className="text-2xl font-bold text-slate-900">{data.legal_sources.chunks_count}</p>
              <p className="text-xs text-slate-500">Chunks indexed</p>
            </div>
            <div>
              <p className="text-lg font-semibold text-green-700">{data.legal_sources.current_versions_count}</p>
              <p className="text-xs text-slate-500">Current versions</p>
            </div>
            <div>
              <p className="text-lg font-semibold text-amber-600">{data.legal_sources.upcoming_versions_count}</p>
              <p className="text-xs text-slate-500">Upcoming versions</p>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}

