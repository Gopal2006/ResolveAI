"use client";

import { useQuery } from "@tanstack/react-query";
import { cases as casesApi } from "@/lib/api";
import { USE_MOCKS } from "@/lib/api";
import { MOCK_CASES } from "@/lib/mocks";
import Link from "next/link";
import { Plus, Search, FolderOpen } from "@/components/icons";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { LoadingSpinner } from "@/components/ui/loading-spinner";
import { Alert } from "@/components/ui/alert";
import { formatDateShort } from "@/lib/utils";
import { useState } from "react";
import type { CaseStatus } from "@/types";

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

export default function CasesListPage() {
  const [search, setSearch] = useState("");

  const { data, isLoading, error } = useQuery({
    queryKey: ["cases"],
    queryFn: () =>
      USE_MOCKS
        ? Promise.resolve({ items: MOCK_CASES, total: 2, page: 1, per_page: 20 })
        : casesApi.list(),
  });

  const allCases = data?.items ?? [];
  const filtered = search
    ? allCases.filter(
        (c) =>
          c.title.toLowerCase().includes(search.toLowerCase()) ||
          c.product_or_service.toLowerCase().includes(search.toLowerCase()) ||
          c.seller_name?.toLowerCase().includes(search.toLowerCase()),
      )
    : allCases;

  return (
    <div className="p-6 lg:p-8 max-w-5xl mx-auto w-full">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">My cases</h1>
          <p className="text-sm text-slate-500 mt-1">
            All your consumer complaint workspaces
          </p>
        </div>
        <Link href="/cases/new">
          <Button>
            <Plus size={16} />
            New complaint
          </Button>
        </Link>
      </div>

      {/* Search */}
      <div className="relative mb-6">
        <Search
          size={16}
          className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
        />
        <input
          type="text"
          placeholder="Search cases…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="w-full pl-9 pr-4 h-10 rounded-lg border border-slate-200 bg-white text-sm focus:outline-none focus:ring-2 focus:ring-[#3730A3]"
        />
      </div>

      {isLoading && (
        <div className="flex items-center justify-center py-20">
          <LoadingSpinner size="lg" />
        </div>
      )}

      {error && (
        <Alert variant="error">Failed to load cases. Please refresh.</Alert>
      )}

      {!isLoading && filtered.length === 0 && (
        <div className="flex flex-col items-center justify-center py-20 text-center">
          <FolderOpen size={36} className="text-slate-300 mb-4" />
          <h3 className="text-base font-semibold text-slate-900 mb-2">
            {search ? "No matching cases" : "No cases yet"}
          </h3>
          {!search && (
            <Link href="/cases/new">
              <Button size="md" className="mt-4">
                <Plus size={16} />
                Create your first case
              </Button>
            </Link>
          )}
        </div>
      )}

      {!isLoading && filtered.length > 0 && (
        <div className="space-y-3">
          {filtered.map((c) => (
            <Link key={c.id} href={`/cases/${c.id}`} className="block group">
              <div className="rounded-lg border border-slate-200 bg-white p-5 hover:border-blue-200 hover:shadow-sm transition-all">
                <div className="flex items-start gap-4">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-3 mb-1">
                      <h2 className="text-sm font-semibold text-slate-900 group-hover:text-blue-600 transition-colors truncate">
                        {c.title}
                      </h2>
                      {statusBadge(c.status)}
                    </div>
                    <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-500 mb-2">
                      <span>{c.product_or_service}</span>
                      {c.seller_name && <span>{c.seller_name}</span>}
                      {c.purchase_date && (
                        <span>Purchased {formatDateShort(c.purchase_date)}</span>
                      )}
                    </div>
                    <p className="text-xs text-slate-600 line-clamp-1">
                      {c.issue_summary}
                    </p>
                  </div>
                  <div className="text-right shrink-0">
                    <p className="text-xs text-slate-400">
                      {formatDateShort(c.updated_at)}
                    </p>
                  </div>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}

