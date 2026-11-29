"use client";

import { use, useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { useSearchParams, useRouter } from "next/navigation";
import Link from "next/link";
import { analysis as analysisApi, ApiClientError, USE_MOCKS } from "@/lib/api";
import { MOCK_ANALYSIS } from "@/lib/mocks";
import {
  Sparkles,
  AlertCircle,
  HelpCircle,
  BookOpen,
  FileText,
  RefreshCw,
  FileEdit,
} from "@/components/icons";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import LatticeLoader from "@/components/ui/lattice-loader";
import { Alert } from "@/components/ui/alert";
import { Card, CardContent } from "@/components/ui/card";
import { useToast } from "@/components/ui/toast";
import { cn } from "@/lib/utils";
import type { FindingClaimType } from "@/types";

function claimTypeBadge(type: FindingClaimType) {
  const map: Record<
    FindingClaimType,
    {
      label: string;
      variant: "blue" | "green" | "amber" | "slate" | "red" | "purple";
      icon: React.ReactNode;
    }
  > = {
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

export default function AnalysisPage({
  params,
}: {
  params: Promise<{ caseId: string }>;
}) {
  const { caseId } = use(params);
  const searchParams = useSearchParams();
  const router = useRouter();
  const toast = useToast();

  const storageKey = `resolveai_analysis_${caseId}`;
  const paramId = searchParams.get("analysisId");

  const [analysisId, setAnalysisId] = useState<string | null>(() => {
    if (paramId) return paramId;
    if (typeof window !== "undefined") {
      const saved = sessionStorage.getItem(storageKey);
      if (saved) return saved;
    }
    if (USE_MOCKS) return MOCK_ANALYSIS.id;
    return null;
  });

  const startMutation = useMutation({
    mutationFn: () =>
      USE_MOCKS
        ? Promise.resolve({
            analysis_id: MOCK_ANALYSIS.id,
            status: "queued",
            status_url: "",
          })
        : analysisApi.start(caseId, {
            analysis_type: "case_assessment",
            language: "en",
          }),
    onSuccess: (data) => {
      setAnalysisId(data.analysis_id);
      if (typeof window !== "undefined") {
        sessionStorage.setItem(storageKey, data.analysis_id);
      }
      router.replace(`/cases/${caseId}/analysis?analysisId=${encodeURIComponent(data.analysis_id)}`);
      toast.info("Analysis queued. Results will appear shortly.");
    },
    onError: (err) => {
      toast.error(
        err instanceof ApiClientError
          ? err.message
          : "Unable to start analysis. Please try again.",
      );
    },
  });

  const { data: analysesList, isLoading: listLoading } = useQuery({
    queryKey: ["analyses", caseId],
    queryFn: () =>
      USE_MOCKS ? Promise.resolve([MOCK_ANALYSIS]) : analysisApi.list(caseId),
    enabled: !analysisId,
  });

  const resolvedAnalysisId = analysisId ?? analysesList?.[0]?.id ?? null;

  const { data: analysisData, error: analysisError } = useQuery({
    queryKey: ["analysis", caseId, resolvedAnalysisId],
    queryFn: () =>
      USE_MOCKS
        ? Promise.resolve(MOCK_ANALYSIS)
        : analysisApi.get(caseId, resolvedAnalysisId!),
    enabled: !!resolvedAnalysisId,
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
      <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900">AI Case Analysis</h1>
          <p className="text-sm text-slate-500 mt-1">
            Evidence-linked assessment of your consumer complaint.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {(!resolvedAnalysisId || analysisData?.status === "failed") && (
            <Button
              onClick={() => startMutation.mutate()}
              isLoading={startMutation.isPending}
            >
              <Sparkles size={15} />
              Start analysis
            </Button>
          )}
          {analysisData?.status === "succeeded" && (
            <>
              <Button
                variant="outline"
                onClick={() => startMutation.mutate()}
                isLoading={startMutation.isPending}
              >
                <RefreshCw size={15} />
                Re-run analysis
              </Button>
              <Link
                href={`/cases/${caseId}/drafts?analysisId=${encodeURIComponent(analysisData.id)}`}
              >
                <Button>
                  <FileEdit size={15} />
                  Generate draft
                </Button>
              </Link>
            </>
          )}
        </div>
      </div>

      {/* Legal disclaimer */}
      <Alert variant="warning">
        <strong>Important:</strong> This analysis is informational only. It is
        not legal advice. All findings are labelled by their source type.
        Citations must be verified before you rely on them. Consult a qualified
        professional where stakes are high or deadlines apply.
      </Alert>

      {analysisError && (
        <Alert variant="error">
          {analysisError instanceof ApiClientError
            ? analysisError.message
            : "Failed to load analysis results."}
        </Alert>
      )}

      {!resolvedAnalysisId && !listLoading && !startMutation.isPending && (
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
          <CardContent className="py-12 flex flex-col items-center gap-4">
            <LatticeLoader
              status="working"
              label="Analysing your case"
              doneLabel="Analysis complete in"
              errorLabel="Failed after"
              pattern="orbit"
              grid={3}
              shape="round"
              color="#3730A3"
              doneColor="#15803D"
              errorColor="#B91C1C"
              cellSize={8}
              gap={3}
              fontSize={15}
              glow
              glowColor="rgba(55, 48, 163, 0.35)"
              showTimer
              className="text-slate-900"
            />
            <p className="text-xs text-slate-500 text-center max-w-sm">
              Retrieving relevant legal provisions and reviewing your evidence…
            </p>
          </CardContent>
        </Card>
      )}

      {analysisData?.status === "failed" && (
        <Alert variant="error">
          The analysis could not be completed
          {analysisData.error_code ? ` (${analysisData.error_code})` : ""}. Your
          case and evidence are safe. Please try again, or check that critical
          facts have been confirmed.
        </Alert>
      )}

      {analysisData?.status === "succeeded" && analysisData.findings && (
        <div className="space-y-4">
          <div className="flex items-center gap-2 text-sm text-slate-500">
            <LatticeLoader
              status="done"
              doneLabel="Analysis complete"
              pattern="orbit"
              grid={3}
              shape="round"
              color="#3730A3"
              doneColor="#15803D"
              cellSize={5}
              gap={2}
              fontSize={14}
              showTimer={false}
              className="text-slate-700"
            />
            <span>· {analysisData.findings.length} findings</span>
          </div>

          {/* Legend */}
          <div className="flex flex-wrap gap-2">
            <span className="text-xs text-slate-500 mr-1">Finding types:</span>
            {(
              [
                "document_fact",
                "legal_information",
                "inference",
                "user_statement",
              ] as FindingClaimType[]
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
            Analysis was run on{" "}
            {analysisData.started_at
              ? new Date(analysisData.started_at).toLocaleString("en-IN")
              : "—"}
            . If you correct facts or add new documents, re-run the analysis to
            get an updated assessment.
          </Alert>
        </div>
      )}
    </div>
  );
}
