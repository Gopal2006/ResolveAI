"use client";

import { use, useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { analysis as analysisApi, USE_MOCKS } from "@/lib/api";
import { MOCK_ANALYSIS } from "@/lib/mocks";
import {
  Sparkles,
  AlertCircle,
  CheckCircle2,
  HelpCircle,
  BookOpen,
  FileText,
  RefreshCw,
  Clock,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { LoadingSpinner } from "@/components/ui/loading-spinner";
import { Alert } from "@/components/ui/alert";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { cn } from "@/lib/utils";
import type { FindingClaimType, AnalysisStatus } from "@/types";

function claimTypeBadge(type: FindingClaimType) {
  const map: Record<FindingClaimType, { label: string; variant: "blue" | "green" | "amber" | "slate" | "red" | "purple"; icon: React.ReactNode }> = {
    document_fact: {
      label: "Document fact",
      variant: "green",
      icon: <FileText size={11} />,
    },
    legal_information: {
      label: "Legal reference",
      variant: "blue",
      icon: <BookOpen size={11} />,
    },
    inference: {
      label: "Inference",
      variant: "amber",
      icon: <Sparkles size={11} />,
    },
    user_statement: {
      label: "Your statement",
      variant: "slate",
      icon: <FileText size={11} />,
    },
    unknown: {
      label: "Unknown",
      variant: "slate",
      icon: <HelpCircle size={11} />,
    },
  };
  const { label, variant, icon } = map[type] ?? map.unknown;
  return (
    <Badge variant={variant} className="gap-1">
      {icon}
      {label}
    </Badge>
  );
}

function statusDisplay(status: AnalysisStatus) {
  const map: Record<AnalysisStatus, { label: string; color: string }> = {
    queued: { label: "Queued", color: "text-slate-500" },
    running: { label: "Running…", color: "text-blue-600" },
    succeeded: { label: "Complete", color: "text-green-600" },
    failed: { label: "Failed", color: "text-red-600" },
    cancelled: { label: "Cancelled", color: "text-slate-400" },
  };
  return map[status] ?? { label: status, color: "text-slate-500" };
}

export default function AnalysisPage({
  params,
}: {
  params: Promise<{ caseId: string }>;
}) {
  const { caseId } = use(params);
  const queryClient = useQueryClient();
  const [analysisId, setAnalysisId] = useState<string | null>(
    USE_MOCKS ? "analysis_mock_001" : null,
  );

  const startMutation = useMutation({
    mutationFn: () =>
      USE_MOCKS
        ? Promise.resolve({
            analysis_id: "analysis_mock_001",
            status: "queued",
            status_url: "",
          })
        : analysisApi.start(caseId, {
            analysis_type: "case_assessment",
            language: "en",
          }),
    onSuccess: (data) => {
      setAnalysisId(data.analysis_id);
    },
  });

  const { data: analysisData, isLoading } = useQuery({
    queryKey: ["analysis", caseId, analysisId],
    queryFn: () =>
      USE_MOCKS
        ? Promise.resolve(MOCK_ANALYSIS)
        : analysisApi.get(caseId, analysisId!),
    enabled: !!analysisId,
    refetchInterval: (query) => {
      const data = query.state.data;
      if (!data) return 3000;
      if (data.status === "queued" || data.status === "running") return 3000;
      return false;
    },
  });

  const isRunning =
    analysisData?.status === "queued" || analysisData?.status === "running";

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900">AI Case Analysis</h1>
          <p className="text-sm text-slate-500 mt-1">
            Evidence-linked assessment of your consumer complaint.
          </p>
        </div>
        {(!analysisId || analysisData?.status === "failed") && (
          <Button
            onClick={() => startMutation.mutate()}
            isLoading={startMutation.isPending}
          >
            <Sparkles size={15} />
            Start analysis
          </Button>
        )}
        {analysisData?.status === "succeeded" && (
          <Button
            variant="outline"
            onClick={() => startMutation.mutate()}
            isLoading={startMutation.isPending}
          >
            <RefreshCw size={15} />
            Re-run analysis
          </Button>
        )}
      </div>

      {/* Legal disclaimer */}
      <Alert variant="warning">
        <strong>Important:</strong> This analysis is informational only. It is
        not legal advice. All findings are labelled by their source type.
        Citations must be verified before you rely on them. Consult a qualified
        professional where stakes are high or deadlines apply.
      </Alert>

      {!analysisId && !startMutation.isPending && (
        <div className="rounded-xl border border-dashed border-slate-200 p-12 text-center">
          <div className="flex h-14 w-14 items-center justify-center rounded-full bg-purple-50 mx-auto mb-4">
            <Sparkles size={24} className="text-purple-500" />
          </div>
          <h2 className="text-base font-semibold text-slate-900 mb-2">
            Ready to analyse your case
          </h2>
          <p className="text-sm text-slate-500 max-w-sm mx-auto mb-6">
            First confirm your extracted facts in the Timeline tab. Then run the
            analysis to get an evidence-linked assessment.
          </p>
          <Button onClick={() => startMutation.mutate()}>
            <Sparkles size={15} />
            Start analysis
          </Button>
        </div>
      )}

      {(isRunning || startMutation.isPending) && (
        <Card>
          <CardContent className="py-10 flex flex-col items-center gap-4">
            <LoadingSpinner size="lg" />
            <div className="text-center">
              <p className="text-sm font-medium text-slate-900">
                Analysis in progress
              </p>
              <p className="text-xs text-slate-500 mt-1">
                Retrieving relevant legal provisions and reviewing your
                evidence…
              </p>
            </div>
          </CardContent>
        </Card>
      )}

      {analysisData?.status === "failed" && (
        <Alert variant="error">
          The analysis could not be completed. Your case and evidence are safe.
          Please try again, or check that critical facts have been confirmed.
        </Alert>
      )}

      {analysisData?.status === "succeeded" && analysisData.findings && (
        <div className="space-y-4">
          <div className="flex items-center gap-2 text-sm text-slate-500">
            <CheckCircle2 size={15} className="text-green-500" />
            Analysis complete · {analysisData.findings.length} findings
          </div>

          {/* Legend */}
          <div className="flex flex-wrap gap-2">
            <span className="text-xs text-slate-500 mr-1">Finding types:</span>
            {(
              ["document_fact", "legal_information", "inference", "user_statement"] as FindingClaimType[]
            ).map((t) => (
              <span key={t}>{claimTypeBadge(t)}</span>
            ))}
          </div>

          {/* Findings */}
          <div className="space-y-4">
            {analysisData.findings.map((finding, i) => (
              <div
                key={finding.id}
                className={cn(
                  "rounded-lg border bg-white p-5",
                  finding.claim_type === "legal_information"
                    ? "border-blue-100"
                    : finding.claim_type === "document_fact"
                      ? "border-green-100"
                      : finding.claim_type === "inference"
                        ? "border-amber-100"
                        : "border-slate-200",
                )}
              >
                <div className="flex items-start justify-between gap-3 mb-3">
                  <span className="text-xs text-slate-400 font-medium">
                    Finding {i + 1}
                  </span>
                  {claimTypeBadge(finding.claim_type)}
                </div>

                <p className="text-sm text-slate-900 leading-relaxed mb-3">
                  {finding.statement}
                </p>

                {finding.uncertainty && (
                  <div className="rounded-md bg-amber-50 border border-amber-100 p-3 mb-3">
                    <p className="text-xs font-medium text-amber-700 mb-1 flex items-center gap-1">
                      <AlertCircle size={12} /> Uncertainty / limitation
                    </p>
                    <p className="text-xs text-amber-800">
                      {finding.uncertainty}
                    </p>
                  </div>
                )}

                {Array.isArray(finding.counterpoints) &&
                  finding.counterpoints.length > 0 && (
                    <div className="rounded-md bg-slate-50 border border-slate-100 p-3">
                      <p className="text-xs font-medium text-slate-600 mb-1">
                        Counter-points / complicating factors
                      </p>
                      <ul className="space-y-1">
                        {(finding.counterpoints as string[]).map((cp, j) => (
                          <li key={j} className="text-xs text-slate-700">
                            · {cp}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
              </div>
            ))}
          </div>

          <Alert variant="info">
            Analysis was run on {analysisData.started_at ? new Date(analysisData.started_at).toLocaleString("en-IN") : "—"}.
            If you correct facts or add new documents, re-run the analysis to
            get an updated assessment.
          </Alert>
        </div>
      )}
    </div>
  );
}

