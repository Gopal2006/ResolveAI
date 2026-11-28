"use client";

import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { loginSchema, type LoginFormData } from "@/lib/schemas";
import { useAuth } from "@/contexts/auth";
import { useRouter, useSearchParams } from "next/navigation";
import { useState, Suspense } from "react";
import Link from "next/link";
import Image from "next/image";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Alert } from "@/components/ui/alert";
import { GuestGuard } from "@/components/auth/auth-guard";
import { ApiClientError } from "@/lib/api";

function LoginForm() {
  const { login } = useAuth();
  const router = useRouter();
  const searchParams = useSearchParams();
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormData>({
    resolver: zodResolver(loginSchema),
  });

  const onSubmit = async (data: LoginFormData) => {
    setServerError(null);
    try {
      await login(data.email, data.password);
      const redirect = searchParams.get("redirect") ?? "/dashboard";
      router.replace(redirect);
    } catch (err) {
      if (err instanceof ApiClientError) {
        if (err.statusCode === 401) {
          setServerError("Incorrect email or password. Please try again.");
        } else {
          setServerError(err.message);
        }
      } else {
        setServerError("Something went wrong. Please try again.");
      }
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
      {serverError && <Alert variant="error">{serverError}</Alert>}

      <Input
        label="Email address"
        type="email"
        autoComplete="email"
        required
        error={errors.email?.message}
        {...register("email")}
      />

      <div className="flex flex-col gap-1">
        <Input
          label="Password"
          type="password"
          autoComplete="current-password"
          required
          error={errors.password?.message}
          {...register("password")}
        />
      </div>

      <Button type="submit" isLoading={isSubmitting} className="w-full" size="lg">
        Sign in
      </Button>

      <p className="text-center text-sm text-slate-500">
        No account?{" "}
        <Link href="/register" className="text-[#3730A3] font-medium hover:underline">
          Create one free
        </Link>
      </p>
    </form>
  );
}

export default function LoginPage() {
  return (
    <GuestGuard>
      <div className="min-h-screen bg-[#F8FAFC] flex flex-col items-center justify-center px-4 py-16">
        <div className="w-full max-w-sm">
          {/* Logo */}
          <Link href="/" className="flex items-center justify-center gap-2.5 mb-8">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#3730A3]">
              <Image src="/favicon-32x32.png" alt="ResolveAI" width={22} height={22} className="rounded-sm" />
            </div>
            <span className="text-lg font-semibold text-slate-900">ResolveAI</span>
          </Link>

          {/* Card */}
          <div className="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
            <div className="mb-6">
              <h1 className="text-xl font-semibold text-slate-900 mb-1">
                Sign in to your account
              </h1>
              <p className="text-sm text-slate-500">
                Access your private case workspace.
              </p>
            </div>

            <Suspense fallback={<div className="py-8 text-center text-sm text-slate-500">Loading…</div>}>
              <LoginForm />
            </Suspense>
          </div>

          <p className="mt-6 text-center text-xs text-slate-400">
            ResolveAI is an information and case-preparation tool, not a law firm.
          </p>
        </div>
      </div>
    </GuestGuard>
  );
}
