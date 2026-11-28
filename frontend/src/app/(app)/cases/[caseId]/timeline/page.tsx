"use client";

import { use } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { facts as factsApi, USE_MOCKS } from "@/lib/api";
import { MOCK_FACTS, MOCK_TIMELINE } from "@/lib/mocks";
import { timeline as timelineApi } from "@/lib/api";
import {
  CheckCircle2,
  AlertCircle,
  HelpCircle,
  FileText,
  Plus,
  User,
  Building2,
  Clock,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { LoadingSpinner } from "@/components/ui/loading-spinner";
import { Alert } from "@/components/ui/alert";
import { formatDate, cn } from "@/lib/utils";
import type { ExtractedFact, CaseEvent, FactReviewStatus, EventOrigin } from "@/types";

function reviewBadge(status: FactReviewStatus) {
  const map = {
    unreviewed: { label: "Needs review", variant: "amber" as const },
    confirmed: { label: "Confirmed", variant: "green" as const },
    corrected: { label: "Corrected", variant: "blue" as const },
    rejected: { label: "Rejected", variant: "slate" as const },
  };
  const { label, variant } = map[status];
  return <Badge variant={variant}>{label}</Badge>;
}

function originBadge(origin: EventOrigin) {
  const map = {
    user_entered: { label: "You entered", variant: "slate" as const, icon: <User size={11} /> },
    extracted: { label: "AI-extracted", variant: "blue" as const, icon: <FileText size={11} /> },
    imported: { label: "Imported", variant: "purple" as const, icon: null },
  };
  const { label, variant, icon } = map[origin] ?? { label: origin, variant: "slate" as const, icon: null };
  return <Badge variant={variant} className="gap-1">{icon}{label}</Badge>;
}

const actorIcons: Record<string, React.ReactNode> = {
  consumer: <User size={14} className="text-blue-500" />,
  seller: <Building2 size={14} className="text-slate-400" />,
  manufacturer: <Building2 size={14} className="text-slate-400" />,
  service_centre: <Building2 size={14} className="text-amber-500" />,
  platform: <Building2 size={14} className="text-purple-400" />,
  unknown: <HelpCircle size={14} className="text-slate-300" />,
};

const fieldKeyLabels: Record<string, string> = {
  purchase_date: "Purchase date",
  invoice_amount: "Invoice amount",
  warranty_duration: "Warranty duration",
  product_model: "Product model",
  rejection_reason: "Rejection reason",
  complaint_date: "Complaint date",
  service_date: "Service date",
};

function FactCard({
  fact,
  caseId,
}: {
  fact: ExtractedFact;
  caseId: string;
}) {
  const queryClient = useQueryClient();

  const reviewMutation = useMutation({
    mutationFn: (data: { review_status: "confirmed" | "rejected" }) =>
      USE_MOCKS
        ? Promise.resolve({ ...fact, ...data })
        : factsApi.review(caseId, fact.id, data),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["facts", caseId] }),
  });

  const displayValue =
    typeof fact.normalised_value === "string" || typeof fact.normalised_value === "number"
      ? String(fact.normalised_value)
      : JSON.stringify(fact.normalised_value);

  return (
    <div
      className={cn(
        "rounded-lg border bg-white p-4",
        fact.review_status === "unreviewed"
          ? "border-amber-200"
          : fact.review_status === "confirmed"
            ? "border-green-200"
            : fact.review_status === "rejected"
              ? "border-slate-200 opacity-60"
              : "border-blue-200",
      )}
    >
      <div className="flex items-start justify-between gap-3 mb-2">
        <div>
          <p className="text-xs font-medium text-slate-500 mb-0.5">
            {fieldKeyLabels[fact.field_key] ?? fact.field_key}
          </p>
          <p className="text-sm font-semibold text-slate-900">{displayValue}</p>
        </div>
        {reviewBadge(fact.review_status)}
      </div>

      <div className="flex flex-wrap gap-2 items-center text-xs text-slate-500 mb-3">
        <span className="flex items-center gap-1">
          <FileText size={11} />
          {fact.extraction_method.replace("_", " ")}
        </span>
        {fact.source_location?.page && (
          <span>Page {fact.source_location.page}</span>
        )}
        {fact.extraction_confidence !== null && (
          <span>
            {Math.round((fact.extraction_confidence ?? 0) * 100)}% confidence
          </span>
        )}
      </div>

      {fact.review_status === "unreviewed" && (
        <div className="flex gap-2">
          <Button
            size="sm"
            variant="outline"
            onClick={() => reviewMutation.mutate({ review_status: "confirmed" })}
            isLoading={reviewMutation.isPending}
            className="text-green-700 border-green-200 hover:bg-green-50"
          >
            <CheckCircle2 size={13} />
            Confirm
          </Button>
          <Button
            size="sm"
            variant="ghost"
            onClick={() => reviewMutation.mutate({ review_status: "rejected" })}
            isLoading={reviewMutation.isPending}
            className="text-slate-500"
          >
            Reject
          </Button>
        </div>
      )}

      {fact.review_status === "confirmed" && (
        <p className="text-xs text-green-600 flex items-center gap-1">
          <CheckCircle2 size={12} />
          Confirmed · Used in analysis
        </p>
      )}
    </div>
  );
}

export default function TimelinePage({
  params,
}: {
  params: Promise<{ caseId: string }>;
}) {
  const { caseId } = use(params);

  const { data: facts, isLoading: factsLoading } = useQuery({
    queryKey: ["facts", caseId],
    queryFn: () =>
      USE_MOCKS
        ? Promise.resolve(MOCK_FACTS.filter((f) => f.case_id === caseId || caseId === "case_mock_001"))
        : factsApi.list(caseId),
  });

  const { data: events, isLoading: eventsLoading } = useQuery({
    queryKey: ["timeline", caseId],
    queryFn: () =>
      USE_MOCKS
        ? Promise.resolve(MOCK_TIMELINE.filter((e) => e.case_id === caseId || caseId === "case_mock_001"))
        : timelineApi.get(caseId),
  });

  const unreviewedFacts = (facts ?? []).filter(
    (f) => f.review_status === "unreviewed",
  );

  return (
    <div className="space-y-8">
      {/* Facts section */}
      <section>
        <div className="flex items-center justify-between mb-4">
          <div>
            <h1 className="text-xl font-bold text-slate-900">
              Extracted facts & timeline
            </h1>
            <p className="text-sm text-slate-500 mt-1">
              Facts extracted from your documents. Confirm or correct each one
              before analysis.
            </p>
          </div>
        </div>

        {unreviewedFacts.length > 0 && (
          <Alert variant="warning" className="mb-4">
            <strong>{unreviewedFacts.length} fact{unreviewedFacts.length !== 1 ? "s" : ""} need your review</strong> before they
            can be used in the AI analysis. Critical facts like purchase date,
            warranty duration, and rejection reason require confirmation.
          </Alert>
        )}

        {factsLoading && (
          <div className="flex items-center justify-center py-10">
            <LoadingSpinner size="md" />
          </div>
        )}

        {!factsLoading && (!facts || facts.length === 0) && (
          <div className="rounded-lg border border-dashed border-slate-200 p-8 text-center">
            <AlertCircle size={24} className="text-slate-300 mx-auto mb-3" />
            <p className="text-sm text-slate-500">
              No extracted facts yet. Upload documents to begin extraction.
            </p>
          </div>
        )}

        {!factsLoading && facts && facts.length > 0 && (
          <div className="grid md:grid-cols-2 gap-3">
            {facts.map((fact) => (
              <FactCard key={fact.id} fact={fact} caseId={caseId} />
            ))}
          </div>
        )}
      </section>

      {/* Timeline section */}
      <section>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-base font-semibold text-slate-900">
            Case timeline
          </h2>
          <Button size="sm" variant="outline">
            <Plus size={14} />
            Add event
          </Button>
        </div>

        {eventsLoading && (
          <div className="flex items-center justify-center py-10">
            <LoadingSpinner size="md" />
          </div>
        )}

        {!eventsLoading && (!events || events.length === 0) && (
          <div className="rounded-lg border border-dashed border-slate-200 p-8 text-center">
            <Clock size={24} className="text-slate-300 mx-auto mb-3" />
            <p className="text-sm text-slate-500">
              Timeline events will appear here as documents are processed.
            </p>
          </div>
        )}

        {!eventsLoading && events && events.length > 0 && (
          <div className="relative">
            {/* Vertical line */}
            <div className="absolute left-4 top-0 bottom-0 w-px bg-slate-100" />

            <div className="space-y-4 pl-10">
              {[...events]
                .sort((a, b) => {
                  if (!a.event_at) return 1;
                  if (!b.event_at) return -1;
                  return new Date(a.event_at).getTime() - new Date(b.event_at).getTime();
                })
                .map((event) => (
                  <div key={event.id} className="relative">
                    {/* Dot */}
                    <div
                      className={cn(
                        "absolute -left-6 top-3 h-3 w-3 rounded-full border-2 border-white",
                        event.confirmation_status === "confirmed"
                          ? "bg-green-400"
                          : event.confirmation_status === "disputed"
                            ? "bg-red-400"
                            : "bg-slate-300",
                      )}
                    />

                    <div className="rounded-lg border border-slate-200 bg-white p-4">
                      <div className="flex items-start justify-between gap-3 mb-1">
                        <div className="flex items-center gap-2">
                          {actorIcons[event.actor] ?? actorIcons.unknown}
                          <p className="text-sm font-medium text-slate-900">
                            {event.description}
                          </p>
                        </div>
                        {originBadge(event.origin)}
                      </div>
                      <div className="flex flex-wrap gap-3 text-xs text-slate-500">
                        {event.event_at ? (
                          <span>
                            {formatDate(event.event_at)}
                            {event.event_date_precision !== "exact" &&
                              event.event_date_precision !== "date_only" && (
                                <span className="ml-1 text-slate-400">
                                  ({event.event_date_precision})
                                </span>
                              )}
                          </span>
                        ) : (
                          <span className="text-slate-400">Date unknown</span>
                        )}
                        <span className="capitalize">{event.actor.replace("_", " ")}</span>
                      </div>
                    </div>
                  </div>
                ))}
            </div>
          </div>
        )}
      </section>

      <Alert variant="info">
        Events marked <strong>AI-extracted</strong> come from your documents.
        Events marked <strong>You entered</strong> are what you told us.
        Conflicting information is shown — not silently resolved.
      </Alert>
    </div>
  );
}

