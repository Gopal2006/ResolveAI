"use client";

import { useQuery } from "@tanstack/react-query";
import { cases as casesApi } from "@/lib/api";
import { USE_MOCKS } from "@/lib/api";
import { MOCK_CASES } from "@/lib/mocks";
import { use } from "react";
import Link from "next/link";
import {
  FileText,
  Clock,
  Sparkles,
  Tag,
  Building2,
  MapPin,
  Calendar,
  Target,
  Pencil,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { LoadingSpinner } from "@/components/ui/loading-spinner";
import { Alert } from "@/components/ui/alert";
import { formatDateShort } from "@/lib/utils";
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

const outcomeLabels: Record<string, string> = {
  repair_or_replacement: "Repair or replacement",
  refund: "Full refund",
  service_completion: "Service completion",
  explanation: "Explanation / accountability",
  other: "Other",
};

export default function CaseOverviewPage({
  params,
}: {
  params: Promise<{ caseId: string }>;
}) {
  const { caseId } = use(params);

  const { data: caseData, isLoading, error } = useQuery({
    queryKey: ["case", caseId],
    queryFn: () =>
      USE_MOCKS
        ? Promise.resolve(MOCK_CASES.find((c) => c.id === caseId) ?? MOCK_CASES[0])
        : casesApi.get(caseId),
  });

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-20">
        <LoadingSpinner size="lg" />
      </div>
    );
  }

  if (error || !caseData) {
    return (
      <Alert variant="error">
        Failed to load case details. Please refresh.
      </Alert>
    );
  }

  const c = caseData;

  return (
    <div className="space-y-6">
      {/* Title / status */}
      <div className="flex items-start justify-between gap-4">
        <div>
          <div className="flex items-center gap-3 mb-1">
            <h1 className="text-xl font-bold text-slate-900">{c.title}</h1>
            {statusBadge(c.status)}
          </div>
          <p className="text-sm text-slate-500">
            Created {formatDateShort(c.created_at)} · Updated{" "}
            {formatDateShort(c.updated_at)}
          </p>
        </div>
        <Button variant="outline" size="sm">
          <Pencil size={14} />
          Edit
        </Button>
      </div>

      {/* Quick actions */}
      <div className="grid md:grid-cols-3 gap-3">
        <Link href={`/cases/${caseId}/documents`}>
          <div className="flex items-center gap-3 rounded-lg border border-slate-200 bg-white p-4 hover:border-blue-200 hover:shadow-sm transition-all">
            <FileText size={18} className="text-blue-500" />
            <div>
              <p className="text-sm font-medium text-slate-900">Documents</p>
              <p className="text-xs text-slate-500">Upload & manage evidence</p>
            </div>
          </div>
        </Link>
        <Link href={`/cases/${caseId}/timeline`}>
          <div className="flex items-center gap-3 rounded-lg border border-slate-200 bg-white p-4 hover:border-blue-200 hover:shadow-sm transition-all">
            <Clock size={18} className="text-amber-500" />
            <div>
              <p className="text-sm font-medium text-slate-900">Timeline</p>
              <p className="text-xs text-slate-500">Events & key dates</p>
            </div>
          </div>
        </Link>
        <Link href={`/cases/${caseId}/analysis`}>
          <div className="flex items-center gap-3 rounded-lg border border-slate-200 bg-white p-4 hover:border-blue-200 hover:shadow-sm transition-all">
            <Sparkles size={18} className="text-purple-500" />
            <div>
              <p className="text-sm font-medium text-slate-900">AI Analysis</p>
              <p className="text-xs text-slate-500">Evidence-linked assessment</p>
            </div>
          </div>
        </Link>
      </div>

      {/* Case details */}
      <div className="grid md:grid-cols-2 gap-5">
        <Card>
          <CardHeader>
            <CardTitle>Issue summary</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-slate-700 leading-relaxed">
              {c.issue_summary}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Case details</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {(
              [
                { icon: Tag, label: "Category", value: c.category },
                { icon: FileText, label: "Product", value: c.product_or_service },
                ...(c.model_or_identifier ? [{ icon: FileText, label: "Model", value: c.model_or_identifier }] : []),
                ...(c.seller_name ? [{ icon: Building2, label: "Seller", value: c.seller_name }] : []),
                ...(c.manufacturer_name ? [{ icon: Building2, label: "Manufacturer", value: c.manufacturer_name }] : []),
                ...(c.purchase_date ? [{ icon: Calendar, label: "Purchase date", value: formatDateShort(c.purchase_date) }] : []),
                ...(c.location ? [{ icon: MapPin, label: "Location", value: `${c.location.city}, ${c.location.state}` }] : []),
                { icon: Target, label: "Requested outcome", value: outcomeLabels[c.requested_outcome] ?? c.requested_outcome },
              ] as Array<{ icon: React.ComponentType<{ size?: number; className?: string }>; label: string; value: string }>
            ).map(({ icon: Icon, label, value }) => (
                <div key={label} className="flex items-start gap-3">
                  <Icon size={15} className="text-slate-400 mt-0.5 shrink-0" />
                  <div className="min-w-0">
                    <p className="text-xs text-slate-500">{label}</p>
                    <p className="text-sm text-slate-900 capitalize">{value}</p>
                  </div>
                </div>
              ))}
          </CardContent>
        </Card>
      </div>

      {/* Disclaimer */}
      <Alert variant="info">
        This case workspace is private to you. Generated analysis and drafts are
        for your review only — always verify before submitting or sharing.
      </Alert>
    </div>
  );
}
