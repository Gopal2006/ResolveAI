"use client";

import { useAuth } from "@/contexts/auth";
import { useQuery } from "@tanstack/react-query";
import { cases as casesApi } from "@/lib/api";
import { USE_MOCKS } from "@/lib/api";
import { MOCK_CASES } from "@/lib/mocks";
import Link from "next/link";
import {
  Plus,
  FolderOpen,
  Clock,
  AlertCircle,
  ArrowRight,
} from "@/components/icons";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { LoadingSpinner } from "@/components/ui/loading-spinner";
import { formatDateShort } from "@/lib/utils";
import type { Case, CaseStatus } from "@/types";

function statusBadge(status: CaseStatus) {
  const map: Record<CaseStatus, { label: string; variant: "blue" | "green" | "amber" | "slate" | "red" | "purple" }> = {
    draft: { label: "Draft", variant: "slate" },
    active: { label: "Active", variant: "blue" },
    waiting: { label: "Waiting", variant: "amber" },
    resolved: { label: "Resolved", variant: "green" },
    closed: { label: "Closed", variant: "slate" },
    archived: { label: "Archived", variant: "slate" },
  };
  const { label, variant } = map[status] ?? { label: status, variant: "slate" };
  return <Badge variant={variant}>{label}</Badge>;
}

function CaseCard({ c }: { c: Case }) {
  return (
    <Link href={`/cases/${c.id}`} className="block group">
      <div className="rounded-xl border border-slate-200 bg-white p-5 hover:border-[#3730A3]/30 hover:shadow-sm transition-all">
        <div className="flex items-start justify-between gap-3 mb-3">
          <div className="min-w-0">
            <h3 className="text-sm font-semibold text-slate-900 group-hover:text-[#3730A3] truncate transition-colors">
              {c.title}
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              {c.product_or_service}
              {c.seller_name ? ` · ${c.seller_name}` : ""}
            </p>
          </div>
          {statusBadge(c.status)}
        </div>
        <p className="text-xs text-slate-600 line-clamp-2 mb-3">
          {c.issue_summary}
        </p>
        <p className="text-xs text-slate-400">
          Updated {formatDateShort(c.updated_at)}
        </p>
      </div>
    </Link>
  );
}

function EmptyCases() {
  return (
    <div className="flex flex-col items-center justify-center py-16 text-center">
      <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-full bg-slate-100">
        <FolderOpen size={24} className="text-slate-400" />
      </div>
      <h3 className="text-base font-semibold text-slate-900 mb-2">
        No cases yet
      </h3>
      <p className="text-sm text-slate-500 max-w-xs mb-6">
        Create your first case to start organising your consumer complaint and
        evidence.
      </p>
      <Link href="/cases/new">
        <Button size="md">
          <Plus size={16} />
          Create a case
        </Button>
      </Link>
    </div>
  );
}

export default function DashboardPage() {
  const { user } = useAuth();

  const { data, isLoading, error } = useQuery({
    queryKey: ["cases"],
    queryFn: () =>
      USE_MOCKS
        ? Promise.resolve({ items: MOCK_CASES, total: 2, page: 1, per_page: 20 })
        : casesApi.list(),
  });

  const allCases = data?.items ?? [];
  const activeCases = allCases.filter((c) =>
    ["active", "waiting", "draft"].includes(c.status),
  );
  const recentCases = [...allCases]
    .sort(
      (a, b) =>
        new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime(),
    )
    .slice(0, 4);
  const resumeCase = activeCases.sort(
    (a, b) =>
      new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime(),
  )[0];

  return (
    <div className="p-6 lg:p-8 max-w-5xl mx-auto w-full">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-8">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">
            {user?.display_name ? `Hello, ${user.display_name.split(" ")[0]}` : "Home"}
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Organise your consumer issue, review evidence, and prepare your next steps.
          </p>
        </div>
        <Link href="/cases/new">
          <Button>
            <Plus size={16} />
            Start a new complaint
          </Button>
        </Link>
      </div>

      {isLoading && (
        <div className="flex items-center justify-center py-20">
          <LoadingSpinner size="lg" />
        </div>
      )}

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 flex items-center gap-3">
          <AlertCircle size={18} className="text-red-500" />
          <p className="text-sm text-red-700">
            Failed to load cases. Please refresh the page.
          </p>
        </div>
      )}

      {!isLoading && !error && allCases.length === 0 && <EmptyCases />}

      {!isLoading && allCases.length > 0 && (
        <div className="space-y-8">
          {/* Resume latest active case */}
          {resumeCase && (
            <section>
              <h2 className="text-sm font-semibold text-slate-700 mb-3">
                Continue where you left off
              </h2>
              <Link
                href={`/cases/${resumeCase.id}`}
                className="block rounded-xl border border-[#3730A3]/20 bg-[#EEF2FF]/40 p-5 hover:border-[#3730A3]/40 transition-colors"
              >
                <div className="flex items-start justify-between gap-4">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2 mb-1">
                      <h3 className="text-base font-semibold text-slate-900 truncate">
                        {resumeCase.title}
                      </h3>
                      {statusBadge(resumeCase.status)}
                    </div>
                    <p className="text-sm text-slate-600 line-clamp-2 mb-2">
                      {resumeCase.issue_summary}
                    </p>
                    <p className="text-xs text-slate-500">
                      Updated {formatDateShort(resumeCase.updated_at)}
                    </p>
                  </div>
                  <span className="inline-flex items-center gap-1 text-sm font-medium text-[#3730A3] shrink-0">
                    Open case
                    <ArrowRight size={15} />
                  </span>
                </div>
              </Link>
            </section>
          )}

          {/* Recent cases */}
          <section>
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <Clock size={16} className="text-slate-400" />
                <h2 className="text-sm font-semibold text-slate-700">
                  Recent cases
                </h2>
              </div>
              <Link
                href="/cases"
                className="text-xs font-medium text-[#3730A3] hover:underline"
              >
                View all
              </Link>
            </div>
            <div className="grid md:grid-cols-2 gap-3">
              {recentCases.map((c) => (
                <CaseCard key={c.id} c={c} />
              ))}
            </div>
          </section>
        </div>
      )}
    </div>
  );
}

