"use client";

import { use, useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { cases as casesApi, ApiClientError, USE_MOCKS } from "@/lib/api";
import { MOCK_CASES } from "@/lib/mocks";
import { caseCreateSchema, type CaseCreateFormData } from "@/lib/schemas";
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
  Trash2,
  X,
} from "@/components/icons";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Select } from "@/components/ui/select";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { LoadingSpinner } from "@/components/ui/loading-spinner";
import { Alert } from "@/components/ui/alert";
import { useToast } from "@/components/ui/toast";
import { formatDateShort } from "@/lib/utils";
import type { Case, CaseStatus } from "@/types";

const CATEGORIES = [
  { value: "electronics", label: "Electronics & Gadgets" },
  { value: "appliances", label: "Home Appliances" },
  { value: "ecommerce", label: "E-commerce / Online Shopping" },
  { value: "telecom", label: "Telecom & Internet Services" },
  { value: "banking", label: "Banking & Financial Services" },
  { value: "insurance", label: "Insurance" },
  { value: "healthcare", label: "Healthcare & Pharmacy" },
  { value: "real_estate", label: "Real Estate" },
  { value: "automotive", label: "Automotive" },
  { value: "food", label: "Food & Restaurants" },
  { value: "education", label: "Education" },
  { value: "other", label: "Other" },
];

const OUTCOMES = [
  { value: "repair_or_replacement", label: "Repair or replacement" },
  { value: "refund", label: "Full refund" },
  { value: "service_completion", label: "Service completion" },
  { value: "explanation", label: "Explanation / accountability" },
  { value: "other", label: "Other / not sure yet" },
];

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

function CaseEditForm({
  caseData,
  onCancel,
  onSaved,
}: {
  caseData: Case;
  onCancel: () => void;
  onSaved: () => void;
}) {
  const toast = useToast();
  const queryClient = useQueryClient();

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<CaseCreateFormData>({
    resolver: zodResolver(caseCreateSchema),
    defaultValues: {
      title: caseData.title,
      category: caseData.category,
      product_or_service: caseData.product_or_service,
      model_or_identifier: caseData.model_or_identifier ?? "",
      seller_name: caseData.seller_name ?? "",
      manufacturer_name: caseData.manufacturer_name ?? "",
      purchase_date: caseData.purchase_date ?? "",
      location_state: caseData.location?.state ?? "",
      location_city: caseData.location?.city ?? "",
      issue_summary: caseData.issue_summary,
      requested_outcome: caseData.requested_outcome,
    },
  });

  const onSubmit = async (data: CaseCreateFormData) => {
    try {
      const payload: Partial<Case> = {
        title: data.title,
        category: data.category,
        product_or_service: data.product_or_service,
        model_or_identifier: data.model_or_identifier || null,
        seller_name: data.seller_name || null,
        manufacturer_name: data.manufacturer_name || null,
        purchase_date: data.purchase_date || null,
        location:
          data.location_state || data.location_city
            ? { state: data.location_state ?? "", city: data.location_city ?? "" }
            : null,
        issue_summary: data.issue_summary,
        requested_outcome: data.requested_outcome,
      };

      if (USE_MOCKS) {
        await new Promise((r) => setTimeout(r, 400));
      } else {
        await casesApi.update(caseData.id, payload);
      }

      await queryClient.invalidateQueries({ queryKey: ["case", caseData.id] });
      await queryClient.invalidateQueries({ queryKey: ["cases"] });
      toast.success("Case details updated.");
      onSaved();
    } catch (err) {
      const msg =
        err instanceof ApiClientError ? err.message : "Failed to update case.";
      toast.error(msg);
    }
  };

  return (
    <form
      onSubmit={handleSubmit(onSubmit)}
      className="rounded-lg border border-slate-200 bg-white p-5 space-y-4"
    >
      <div className="flex items-center justify-between border-b border-slate-100 pb-3">
        <h2 className="text-base font-semibold text-slate-900">Edit case details</h2>
        <button
          type="button"
          onClick={onCancel}
          className="p-1 text-slate-400 hover:text-slate-600 rounded"
          aria-label="Cancel editing"
        >
          <X size={16} />
        </button>
      </div>

      <Input
        label="Case title"
        required
        error={errors.title?.message}
        {...register("title")}
      />

      <div className="grid md:grid-cols-2 gap-4">
        <Select
          label="Category"
          required
          options={CATEGORIES}
          error={errors.category?.message}
          {...register("category")}
        />
        <Input
          label="Product or service"
          required
          error={errors.product_or_service?.message}
          {...register("product_or_service")}
        />
      </div>

      <div className="grid md:grid-cols-2 gap-4">
        <Input
          label="Model or identifier"
          error={errors.model_or_identifier?.message}
          {...register("model_or_identifier")}
        />
        <Input
          label="Purchase date"
          type="date"
          error={errors.purchase_date?.message}
          {...register("purchase_date")}
        />
      </div>

      <div className="grid md:grid-cols-2 gap-4">
        <Input
          label="Seller / retailer"
          error={errors.seller_name?.message}
          {...register("seller_name")}
        />
        <Input
          label="Manufacturer"
          error={errors.manufacturer_name?.message}
          {...register("manufacturer_name")}
        />
      </div>

      <div className="grid md:grid-cols-2 gap-4">
        <Input
          label="State"
          error={errors.location_state?.message}
          {...register("location_state")}
        />
        <Input
          label="City"
          error={errors.location_city?.message}
          {...register("location_city")}
        />
      </div>

      <Textarea
        label="Issue summary"
        required
        rows={4}
        error={errors.issue_summary?.message}
        {...register("issue_summary")}
      />

      <Select
        label="Requested outcome"
        required
        options={OUTCOMES}
        error={errors.requested_outcome?.message}
        {...register("requested_outcome")}
      />

      <div className="flex gap-3 pt-2">
        <Button type="submit" isLoading={isSubmitting}>
          Save changes
        </Button>
        <Button type="button" variant="outline" onClick={onCancel} disabled={isSubmitting}>
          Cancel
        </Button>
      </div>
    </form>
  );
}

export default function CaseOverviewPage({
  params,
}: {
  params: Promise<{ caseId: string }>;
}) {
  const { caseId } = use(params);
  const router = useRouter();
  const toast = useToast();
  const queryClient = useQueryClient();
  const [isEditing, setIsEditing] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);

  const { data: caseData, isLoading, error } = useQuery({
    queryKey: ["case", caseId],
    queryFn: () =>
      USE_MOCKS
        ? Promise.resolve(MOCK_CASES.find((c) => c.id === caseId) ?? MOCK_CASES[0])
        : casesApi.get(caseId),
  });

  const deleteMutation = useMutation({
    mutationFn: () =>
      USE_MOCKS ? Promise.resolve({ job_id: "mock" }) : casesApi.delete(caseId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["cases"] });
      toast.success("Case deletion started.");
      router.push("/cases");
    },
    onError: (err) => {
      const msg =
        err instanceof ApiClientError ? err.message : "Failed to delete case.";
      toast.error(msg);
      setConfirmDelete(false);
    },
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
        {error instanceof ApiClientError
          ? error.message
          : "Failed to load case details. Please refresh."}
      </Alert>
    );
  }

  const c = caseData;

  return (
    <div className="space-y-6">
      {/* Title / status */}
      <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-3 mb-1">
            <h1 className="text-xl font-bold text-slate-900">{c.title}</h1>
            {statusBadge(c.status)}
          </div>
          <p className="text-sm text-slate-500">
            Created {formatDateShort(c.created_at)} · Updated{" "}
            {formatDateShort(c.updated_at)}
          </p>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          {!isEditing && (
            <Button variant="outline" size="sm" onClick={() => setIsEditing(true)}>
              <Pencil size={14} />
              Edit
            </Button>
          )}
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setConfirmDelete(true)}
            className="text-red-600 hover:bg-red-50 hover:text-red-700"
          >
            <Trash2 size={14} />
            Delete
          </Button>
        </div>
      </div>

      {/* Delete confirmation */}
      {confirmDelete && (
        <Alert variant="error" title="Delete this case?">
          <p className="mb-3">
            This will revoke access to the case and enqueue deletion of all
            uploaded documents, extracted text, and analysis runs. This action
            cannot be undone.
          </p>
          <div className="flex gap-2">
            <Button
              size="sm"
              variant="destructive"
              isLoading={deleteMutation.isPending}
              onClick={() => deleteMutation.mutate()}
            >
              Confirm delete
            </Button>
            <Button
              size="sm"
              variant="outline"
              disabled={deleteMutation.isPending}
              onClick={() => setConfirmDelete(false)}
            >
              Cancel
            </Button>
          </div>
        </Alert>
      )}

      {isEditing && (
        <CaseEditForm
          caseData={c}
          onCancel={() => setIsEditing(false)}
          onSaved={() => setIsEditing(false)}
        />
      )}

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
                ...(c.location && (c.location.city || c.location.state)
                  ? [{ icon: MapPin, label: "Location", value: [c.location.city, c.location.state].filter(Boolean).join(", ") }]
                  : []),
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
