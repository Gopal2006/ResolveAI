"use client";

import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { registerSchema, type RegisterFormData } from "@/lib/schemas";
import { useAuth } from "@/contexts/auth";
import { useRouter } from "next/navigation";
import { useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { CheckCircle2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Alert } from "@/components/ui/alert";
import { GuestGuard } from "@/components/auth/auth-guard";
import { ApiClientError } from "@/lib/api";

const highlights = [
  "Private case workspace — only you can see it",
  "Secure document upload and extraction",
  "Evidence-linked AI analysis with source references",
];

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
          setServerError("An account with this email already exists. Please sign in.");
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

      <div className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-3">
        <p className="text-xs text-slate-600 leading-relaxed">
          By creating an account you agree that your uploaded documents and case information may be processed by AI systems to extract facts and generate analysis. Your documents are private and are not used for model training by default.
        </p>
      </div>

      <Button type="submit" isLoading={isSubmitting} className="w-full" size="lg">
        Create account
      </Button>

      <p className="text-center text-sm text-slate-500">
        Already have an account?{" "}
        <Link href="/login" className="text-[#3730A3] font-medium hover:underline">
          Sign in
        </Link>
      </p>
    </form>
  );
}

export default function RegisterPage() {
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
            <div className="mb-5">
              <h1 className="text-xl font-semibold text-slate-900 mb-1">
                Create your account
              </h1>
              <p className="text-sm text-slate-500">
                Start your private consumer complaint workspace.
              </p>
            </div>

            {/* Highlights */}
            <ul className="mb-5 space-y-2">
              {highlights.map((item) => (
                <li key={item} className="flex items-start gap-2 text-xs text-slate-700">
                  <CheckCircle2 size={14} className="text-[#15803D] mt-0.5 shrink-0" />
                  {item}
                </li>
              ))}
            </ul>

            <RegisterForm />
          </div>

          <p className="mt-6 text-center text-xs text-slate-400">
            ResolveAI is an information and case-preparation tool, not a law firm.
          </p>
        </div>
      </div>
    </GuestGuard>
  );
}
