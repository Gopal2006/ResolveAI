"use client";

import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { registerSchema, type RegisterFormData } from "@/lib/schemas";
import { useAuth } from "@/contexts/auth";
import { useRouter } from "next/navigation";
import { useState } from "react";
import Link from "next/link";
import { Scale, CheckCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Alert } from "@/components/ui/alert";
import { GuestGuard } from "@/components/auth/auth-guard";
import { ApiClientError } from "@/lib/api";

function RegisterForm() {
  const { register: registerUser } = useAuth();
  const router = useRouter();
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterFormData>({
    resolver: zodResolver(registerSchema),
  });

  const onSubmit = async (data: RegisterFormData) => {
    setServerError(null);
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
        setServerError("An unexpected error occurred. Please try again.");
      }
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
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
        error={errors.email?.message}
        {...register("email")}
      />

      <Input
        label="Password"
        type="password"
        autoComplete="new-password"
        required
        hint="At least 8 characters with one uppercase letter and one number"
        error={errors.password?.message}
        {...register("password")}
      />

      <Input
        label="Confirm password"
        type="password"
        autoComplete="new-password"
        required
        error={errors.confirm_password?.message}
        {...register("confirm_password")}
      />

      {/* Consent note */}
      <div className="rounded-md bg-slate-50 border border-slate-100 p-3">
        <p className="text-xs text-slate-600 leading-relaxed">
          By creating an account you agree that your uploaded documents and case
          information may be processed by AI systems to extract facts and
          generate analysis. Your documents are private, encrypted, and are
          not used for model training by default.
        </p>
      </div>

      <Button
        type="submit"
        isLoading={isSubmitting}
        className="w-full"
        size="lg"
      >
        Create account
      </Button>

      <p className="text-center text-xs text-slate-500">
        Already have an account?{" "}
        <Link href="/login" className="text-blue-600 font-medium hover:underline">
          Sign in
        </Link>
      </p>
    </form>
  );
}

export default function RegisterPage() {
  return (
    <GuestGuard>
      <div className="min-h-screen bg-slate-50 flex flex-col items-center justify-center px-4 py-12">
        <div className="w-full max-w-sm">
          <Link href="/" className="flex items-center justify-center gap-2 mb-8">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-blue-600">
              <Scale size={18} className="text-white" />
            </div>
            <span className="text-lg font-semibold text-slate-900">
              ResolveAI
            </span>
          </Link>

          <div className="rounded-xl border border-slate-200 bg-white p-8 shadow-sm">
            <h1 className="text-xl font-bold text-slate-900 mb-1">
              Create your account
            </h1>
            <p className="text-sm text-slate-500 mb-4">
              Start your private consumer case workspace.
            </p>

            <div className="mb-5 space-y-1.5">
              {[
                "Private case workspace",
                "Secure document upload",
                "Evidence-linked AI analysis",
              ].map((f) => (
                <div key={f} className="flex items-center gap-2 text-xs text-slate-600">
                  <CheckCircle size={13} className="text-green-500 shrink-0" />
                  {f}
                </div>
              ))}
            </div>

            <RegisterForm />
          </div>
        </div>
      </div>
    </GuestGuard>
  );
}

