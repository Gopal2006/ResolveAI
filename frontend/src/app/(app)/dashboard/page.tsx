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
  CheckCircle2,
  AlertCircle,
  FileText,
} from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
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
      <div className="rounded-lg border border-slate-200 bg-white p-5 hover:border-blue-200 hover:shadow-sm transition-all">
        <div className="flex items-start justify-between gap-3 mb-3">
          <div className="min-w-0">
            <h3 className="text-sm font-semibold text-slate-900 group-hover:text-blue-600 truncate transition-colors">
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
  const resolvedCases = allCases.filter((c) =>
    ["resolved", "closed"].includes(c.status),
  );
  const recentCases = [...allCases]
    .sort(
      (a, b) =>
        new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime(),
    )
    .slice(0, 4);

  const stats = [
    { label: "Active cases", value: activeCases.length, icon: FileText, color: "text-blue-600" },
    { label: "Resolved", value: resolvedCases.length, icon: CheckCircle2, color: "text-green-600" },
    { label: "Total", value: allCases.length, icon: FolderOpen, color: "text-slate-500" },
  ];

  return (
    <div className="p-6 lg:p-8 max-w-5xl mx-auto w-full">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            {user?.display_name ? `Hello, ${user.display_name.split(" ")[0]}` : "Dashboard"}
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Manage your consumer complaint cases
          </p>
        </div>
        <Link href="/cases/new">
          <Button>
            <Plus size={16} />
            New case
          </Button>
        </Link>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-3 gap-4 mb-8">
        {stats.map(({ label, value, icon: Icon, color }) => (
          <Card key={label}>
            <CardContent className="pt-5">
              <div className="flex items-center gap-3">
                <Icon size={18} className={color} />
                <div>
                  <p className="text-2xl font-bold text-slate-900">{value}</p>
                  <p className="text-xs text-slate-500">{label}</p>
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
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
          {/* Recent activity */}
          <section>
            <div className="flex items-center gap-2 mb-4">
              <Clock size={16} className="text-slate-400" />
              <h2 className="text-sm font-semibold text-slate-700">
                Recently updated
              </h2>
            </div>
            <div className="grid md:grid-cols-2 gap-3">
              {recentCases.map((c) => (
                <CaseCard key={c.id} c={c} />
              ))}
            </div>
          </section>

          {activeCases.length > 0 && (
            <section>
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-sm font-semibold text-slate-700">
                  Active cases
                </h2>
                <Link
                  href="/cases"
                  className="text-xs text-blue-600 hover:underline"
                >
                  View all
                </Link>
              </div>
              <div className="grid md:grid-cols-2 gap-3">
                {activeCases.map((c) => (
                  <CaseCard key={c.id} c={c} />
                ))}
              </div>
            </section>
          )}
        </div>
      )}
    </div>
  );
}

