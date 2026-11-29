"use client";

import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { registerSchema, type RegisterFormData } from "@/lib/schemas";
import { useAuth } from "@/contexts/auth";
import { useRouter } from "next/navigation";
import { useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { Eye, EyeOff, Check } from "@/components/icons";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Alert } from "@/components/ui/alert";
import { GuestGuard } from "@/components/auth/auth-guard";
import { RegisterImpactPanel } from "@/components/auth/register-impact-panel";
import { ApiClientError } from "@/lib/api";

function RegisterForm() {
  const { register: registerUser } = useAuth();
  const router = useRouter();
  const [serverError, setServerError] = useState<string | null>(null);
  const [agreedToTerms, setAgreedToTerms] = useState(false);
  const [termsError, setTermsError] = useState<string | null>(null);
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterFormData>({
    resolver: zodResolver(registerSchema),
  });

  const onSubmit = async (data: RegisterFormData) => {
    setServerError(null);
    setTermsError(null);
    if (!agreedToTerms) {
      setTermsError("Please agree to the document processing terms to continue.");
      return;
    }
    try {
      await registerUser({
        email: data.email,
        password: data.password,
        display_name: data.display_name,
      });
      router.replace("/dashboard");
    } catch (err) {
      if (err instanceof ApiClientError) {
        if (err.statusCode === 409) {
          setServerError(
            "An account with this email already exists. Please sign in.",
          );
        } else {
          setServerError(err.message);
        }
      } else {
        setServerError("Something went wrong. Please try again.");
      }
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-2.5" noValidate>
      {serverError && <Alert variant="error">{serverError}</Alert>}

      <Input
        label="Your name"
        type="text"
        autoComplete="name"
        required
        placeholder="e.g. Priya Sharma"
        error={errors.display_name?.message}
        {...register("display_name")}
      />

      <Input
        label="Email address"
        type="email"
        autoComplete="email"
        required
        placeholder="you@example.com"
        error={errors.email?.message}
        {...register("email")}
      />

      {/* Password with visibility toggle */}
      <div className="relative">
        <Input
          label="Password"
          type={showPassword ? "text" : "password"}
          autoComplete="new-password"
          required
          placeholder="Create a strong password"
          hint="At least 8 characters, one uppercase, one number"
          className="pr-10"
          error={errors.password?.message}
          {...register("password")}
        />
        <button
          type="button"
          onClick={() => setShowPassword((v) => !v)}
          aria-label={showPassword ? "Hide password" : "Show password"}
          aria-pressed={showPassword}
          className="absolute right-2.5 top-[34px] inline-flex h-7 w-7 items-center justify-center rounded-md text-slate-400 transition-colors hover:text-slate-600 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#3730A3]"
        >
          {showPassword ? (
            <EyeOff className="h-4 w-4" aria-hidden="true" />
          ) : (
            <Eye className="h-4 w-4" aria-hidden="true" />
          )}
        </button>
      </div>

      {/* Confirm password with visibility toggle */}
      <div className="relative">
        <Input
          label="Confirm password"
          type={showConfirmPassword ? "text" : "password"}
          autoComplete="new-password"
          required
          placeholder="Re-enter your password"
          className="pr-10"
          error={errors.confirm_password?.message}
          {...register("confirm_password")}
        />
        <button
          type="button"
          onClick={() => setShowConfirmPassword((v) => !v)}
          aria-label={
            showConfirmPassword
              ? "Hide confirm password"
              : "Show confirm password"
          }
          aria-pressed={showConfirmPassword}
          className="absolute right-2.5 top-[34px] inline-flex h-7 w-7 items-center justify-center rounded-md text-slate-400 transition-colors hover:text-slate-600 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#3730A3]"
        >
          {showConfirmPassword ? (
            <EyeOff className="h-4 w-4" aria-hidden="true" />
          ) : (
            <Eye className="h-4 w-4" aria-hidden="true" />
          )}
        </button>
      </div>

      {/* Legal notice with custom checkbox */}
      <div
        className={`rounded-xl border p-2.5 transition-colors ${
          termsError
            ? "border-red-300 bg-red-50/50"
            : "border-slate-200 bg-slate-50"
        }`}
      >
        <label className="flex cursor-pointer items-start gap-2.5 select-none">
          <span className="relative mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center">
            <input
              type="checkbox"
              checked={agreedToTerms}
              onChange={(e) => {
                setAgreedToTerms(e.target.checked);
                if (e.target.checked) setTermsError(null);
              }}
              className="peer sr-only"
            />
            <span
              aria-hidden="true"
              className={`flex h-4 w-4 items-center justify-center rounded-[5px] border transition-all duration-150 peer-focus-visible:ring-2 peer-focus-visible:ring-[#3730A3] peer-focus-visible:ring-offset-1 ${
                agreedToTerms
                  ? "border-[#3730A3] bg-[#3730A3] text-white shadow-xs"
                  : termsError
                    ? "border-red-400 bg-white"
                    : "border-slate-300 bg-white hover:border-[#3730A3]/60"
              }`}
            >
              {agreedToTerms && <Check className="h-3 w-3 stroke-[2.5]" />}
            </span>
          </span>
          <span className="text-xs leading-relaxed text-slate-600">
            By creating an account you agree that your uploaded documents and
            case information may be processed by AI systems to extract facts and
            generate analysis. Your documents are private and not used for model
            training by default.
          </span>
        </label>
        {termsError && (
          <p className="mt-1.5 pl-6 text-xs text-red-600" role="alert">
            {termsError}
          </p>
        )}
      </div>

      <Button
        type="submit"
        isLoading={isSubmitting}
        className="w-full"
        size="lg"
      >
        Create account
      </Button>

      <p className="text-center text-sm text-slate-500">
        Already have an account?{" "}
        <Link
          href="/login"
          className="font-medium text-[#3730A3] hover:underline"
        >
          Sign in
        </Link>
      </p>
    </form>
  );
}

export default function RegisterPage() {
  return (
    <GuestGuard>
      {/*
        Layout rules:
        ─────────────────────────────────────────────────────────────────
        h-[100dvh]  → always fills the visible browser viewport on every
                      device. dvh = "dynamic viewport height": shrinks when
                      the mobile address-bar is shown, expands when hidden.
                      Tailwind also emits a 100vh fallback for older browsers.

        overflow-hidden on <main>  → zero page-level scroll, ever.

        Left column layout:
          • <header>  shrink-0  — brand, always pinned to top
          • <div flex-1 overflow-y-auto>  — form zone. This is the ONLY
            place scroll can appear, and ONLY when the viewport is so short
            that the form genuinely overflows (e.g. landscape phone ≲500 px
            tall, 320 px phones, etc.). On normal devices it stays still.
            Brand and footer remain pinned regardless.
          • <footer>  shrink-0  — legal note, always pinned to bottom

        Responsive padding tiers:
          mobile  px-5  py-3   → compact, thumb-friendly
          sm      px-8  py-4   → larger phones / small tablets (≥640 px)
          lg      px-10 py-5   → desktop left column (≥1024 px)
          xl      px-14 py-6   → large monitors (≥1280 px)

        Right column:
          hidden on mobile + tablet → full viewport given to the form.
          Visible at lg+ as a full-height impact panel.
          Padding scales: lg p-4 → xl p-5 for more breathing room.
        ─────────────────────────────────────────────────────────────────
      */}
      <main className="h-[100dvh] overflow-hidden bg-white lg:grid lg:grid-cols-2">

        {/* ── Left: Brand · Form · Footer ──────────────────────────── */}
        <div className="flex h-full flex-col px-5 py-3 sm:px-8 sm:py-4 lg:px-10 lg:py-5 xl:px-14 xl:py-6">

          {/* Brand — fixed to top */}
          <header className="shrink-0 pb-2 sm:pb-3">
            <Link
              href="/"
              className="inline-flex items-center gap-2.5 rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#3730A3]"
            >
              <Image
                src="/icon-192.png"
                alt="ResolveAI"
                width={34}
                height={34}
                className="rounded-lg"
              />
              <span className="text-lg font-semibold tracking-tight text-slate-900">
                ResolveAI
              </span>
            </Link>
          </header>

          {/*
            Form zone — takes all remaining space between header and footer.
            overflow-y-auto: scroll activates automatically via CSS only when
            the form content is taller than the available space.
            This happens on:
              • Landscape phones (height ≲ 500 px)
              • 320 px small phones
              • Very short laptop windows
            On all normal devices the content fits and no scroll handle appears.
            items-start: aligns form to top-center so scroll starts from the top.
          */}
          <div className="min-h-0 flex-1 overflow-y-auto">
            {/*
              Inner wrapper: flex column that fills at least the full available
              height so the form is vertically centred when it fits, but can
              grow taller on short screens to allow scroll.
            */}
            <div className="flex min-h-full flex-col justify-center py-2 sm:py-3">
              <div className="mx-auto w-full max-w-md">
                <div className="mb-3 sm:mb-4">
                  <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
                    Create your account
                  </h1>
                  <p className="mt-1 text-sm text-slate-500">
                    Start your private consumer complaint workspace.
                  </p>
                </div>
                <RegisterForm />
              </div>
            </div>
          </div>

          {/* Footer — fixed to bottom */}
          <footer className="shrink-0 flex flex-col items-start justify-between gap-1 border-t border-slate-100 pt-2.5 text-xs text-slate-400 sm:flex-row sm:items-center sm:pt-3">
            <span>&copy; 2026 ResolveAI</span>
            <span>Information &amp; case-preparation tool, not a law firm.</span>
          </footer>
        </div>

        {/* ── Right: Impact panel (desktop only) ───────────────────── */}
        {/*
          hidden below lg: mobile and tablet get the full viewport for the form.
          lg:p-4 / xl:p-5: panel gets comfortable inset padding that scales up
          on larger monitors so the rounded panel doesn't hug the edges.
        */}
        <div className="hidden lg:flex lg:h-full lg:flex-col lg:bg-white lg:p-4 xl:p-5">
          <RegisterImpactPanel />
        </div>

      </main>
    </GuestGuard>
  );
}
