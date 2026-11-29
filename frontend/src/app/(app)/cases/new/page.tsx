"use client";

import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { caseCreateSchema, type CaseCreateFormData } from "@/lib/schemas";
import { cases as casesApi, ApiClientError } from "@/lib/api";
import { useRouter } from "next/navigation";
import { useState, type MouseEvent } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Select } from "@/components/ui/select";
import { Alert } from "@/components/ui/alert";
import { Breadcrumb } from "@/components/layout/nav";
import Stepper, { Step } from "@/components/ui/stepper";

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

const INDIAN_STATES = [
  "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh",
  "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka",
  "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram",
  "Nagaland", "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu",
  "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal",
  "Delhi", "Jammu & Kashmir", "Ladakh", "Chandigarh", "Puducherry",
].map((s) => ({ value: s, label: s }));

const STEP_FIELDS: Record<number, (keyof CaseCreateFormData)[]> = {
  1: ["title", "category", "product_or_service"],
  2: [],
  3: [],
  4: ["issue_summary", "requested_outcome"],
};

export default function NewCasePage() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const [serverError, setServerError] = useState<string | null>(null);
  const [step, setStep] = useState(1);

  const {
    register,
    handleSubmit,
    trigger,
    formState: { errors, isSubmitting },
  } = useForm<CaseCreateFormData>({
    resolver: zodResolver(caseCreateSchema),
    mode: "onTouched",
    defaultValues: {
      requested_outcome: "repair_or_replacement",
    },
  });

  const onSubmit = async (data: CaseCreateFormData) => {
    setServerError(null);
    try {
      const payload = {
        ...data,
        location:
          data.location_state || data.location_city
            ? { state: data.location_state ?? "", city: data.location_city ?? "" }
            : undefined,
      };
      const created = await casesApi.create(payload);
      await queryClient.invalidateQueries({ queryKey: ["cases"] });
      router.push(`/cases/${created.id}`);
    } catch (err) {
      if (err instanceof ApiClientError) {
        setServerError(err.message);
      } else {
        setServerError("An unexpected error occurred. Please try again.");
      }
    }
  };

  const handleStepChange = async (nextStep: number) => {
    if (nextStep > step) {
      const fields = STEP_FIELDS[step];
      if (fields && fields.length > 0) {
        const valid = await trigger(fields);
        if (!valid) return;
      }
    }
    setStep(nextStep);
  };

  const handleNextClick = async (event: MouseEvent<HTMLButtonElement>) => {
    event.preventDefault();
    const fields = STEP_FIELDS[step];
    if (fields && fields.length > 0) {
      const valid = await trigger(fields);
      if (!valid) return;
    }
    if (step < 4) {
      setStep(step + 1);
    } else {
      await handleSubmit(onSubmit)();
    }
  };

  return (
    <div className="p-6 lg:p-8 max-w-3xl mx-auto w-full">
      <Breadcrumb
        items={[
          { label: "Cases", href: "/cases" },
          { label: "New case" },
        ]}
      />

      <div className="mt-6 mb-8 flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Create a case</h1>
          <p className="text-sm text-slate-500 mt-1">
            Describe your consumer dispute step by step. You can add documents and details later.
          </p>
        </div>
        <button
          type="button"
          onClick={() => router.back()}
          className="text-sm font-medium text-slate-500 hover:text-slate-800 transition-colors self-start sm:self-auto"
        >
          Cancel
        </button>
      </div>

      {serverError && (
        <div className="mb-6">
          <Alert variant="error">{serverError}</Alert>
        </div>
      )}

      <form onSubmit={handleSubmit(onSubmit)} noValidate>
        <Stepper
          step={step}
          onStepChange={handleStepChange}
          theme="light"
          accentColor="#3730A3"
          radius={16}
          width="100%"
          backButtonText="Back"
          nextButtonText="Continue"
          completeButtonText={isSubmitting ? "Creating case…" : "Create case"}
          backButtonProps={{ disabled: isSubmitting }}
          nextButtonProps={{
            disabled: isSubmitting,
            onClick: handleNextClick,
          }}
        >
          <Step title="Overview">
            <div className="space-y-4 py-1">
              <div>
                <h2 className="text-base font-semibold text-slate-900">
                  Case overview
                </h2>
                <p className="text-xs text-slate-500 mt-0.5">
                  Start with a short title and what product or service is involved.
                </p>
              </div>

              <Input
                label="Case title"
                required
                placeholder="e.g. Laptop warranty rejection — Dell XPS 15"
                hint="A short, descriptive title for this dispute"
                error={errors.title?.message}
                {...register("title")}
              />

              <Select
                label="Category"
                required
                placeholder="Select a category"
                options={CATEGORIES}
                error={errors.category?.message}
                {...register("category")}
              />

              <Input
                label="Product or service"
                required
                placeholder="e.g. Laptop, Air purifier, Internet service"
                error={errors.product_or_service?.message}
                {...register("product_or_service")}
              />

              <Input
                label="Model or identifier"
                placeholder="e.g. Dell XPS 15 9530, Order #ABC123 (optional)"
                error={errors.model_or_identifier?.message}
                {...register("model_or_identifier")}
              />
            </div>
          </Step>

          <Step title="Parties">
            <div className="space-y-4 py-1">
              <div>
                <h2 className="text-base font-semibold text-slate-900">
                  Seller and manufacturer
                </h2>
                <p className="text-xs text-slate-500 mt-0.5">
                  Optional — add the retailer, platform, or brand if you know them.
                </p>
              </div>

              <div className="grid md:grid-cols-2 gap-4">
                <Input
                  label="Seller / retailer name"
                  placeholder="e.g. Reliance Digital, Flipkart (optional)"
                  error={errors.seller_name?.message}
                  {...register("seller_name")}
                />
                <Input
                  label="Manufacturer name"
                  placeholder="e.g. Dell, Samsung (optional)"
                  error={errors.manufacturer_name?.message}
                  {...register("manufacturer_name")}
                />
              </div>
            </div>
          </Step>

          <Step title="Date & location">
            <div className="space-y-4 py-1">
              <div>
                <h2 className="text-base font-semibold text-slate-900">
                  Date and location
                </h2>
                <p className="text-xs text-slate-500 mt-0.5">
                  Optional — helps establish warranty periods and jurisdiction.
                </p>
              </div>

              <Input
                label="Purchase or service date"
                type="date"
                hint="Leave blank if unknown — you can add this from your invoice later"
                error={errors.purchase_date?.message}
                {...register("purchase_date")}
              />
              <div className="grid md:grid-cols-2 gap-4">
                <Select
                  label="State"
                  placeholder="Select state (optional)"
                  options={INDIAN_STATES}
                  error={errors.location_state?.message}
                  {...register("location_state")}
                />
                <Input
                  label="City"
                  placeholder="e.g. Jaipur (optional)"
                  error={errors.location_city?.message}
                  {...register("location_city")}
                />
              </div>
            </div>
          </Step>

          <Step title="Issue & outcome">
            <div className="space-y-4 py-1">
              <div>
                <h2 className="text-base font-semibold text-slate-900">
                  Issue and outcome
                </h2>
                <p className="text-xs text-slate-500 mt-0.5">
                  Explain what went wrong and what resolution you are looking for.
                </p>
              </div>

              <Textarea
                label="Describe the issue"
                required
                rows={5}
                placeholder="Describe what went wrong. For example: the laptop display failed within the warranty period. The authorised service centre rejected the claim, stating physical damage which I dispute."
                hint="Plain language is fine. Avoid legal jargon — ResolveAI will help identify relevant provisions."
                error={errors.issue_summary?.message}
                {...register("issue_summary")}
              />

              <Select
                label="What outcome are you seeking?"
                required
                options={OUTCOMES}
                error={errors.requested_outcome?.message}
                {...register("requested_outcome")}
              />

              <Alert variant="info">
                <strong>What happens next:</strong> After creating the case, you can
                upload your documents — invoices, warranty cards, emails, service
                reports. ResolveAI will extract facts and help you build a timeline.
              </Alert>
            </div>
          </Step>
        </Stepper>
      </form>
    </div>
  );
}
