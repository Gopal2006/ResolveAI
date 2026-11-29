"use client";

import { useEffect } from "react";
import Link from "next/link";
import { AlertCircle, RefreshCw } from "@/components/icons";
import { Button } from "@/components/ui/button";

export default function AppError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    console.error("Workspace error:", error.digest ?? error.message);
  }, [error]);

  return (
    <div className="flex-1 flex flex-col items-center justify-center px-6 py-20 text-center">
      <div className="flex h-12 w-12 items-center justify-center rounded-full bg-red-50 border border-red-100 mb-4">
        <AlertCircle size={22} className="text-red-600" />
      </div>
      <h1 className="text-lg font-bold text-slate-900 mb-2">
        Unable to load this view
      </h1>
      <p className="text-sm text-slate-500 max-w-md mb-6">
        We encountered an unexpected error. Please try again or return to your
        dashboard.
      </p>
      <div className="flex gap-3">
        <Button onClick={() => reset()}>
          <RefreshCw size={15} />
          Retry
        </Button>
        <Link href="/dashboard">
          <Button variant="outline">Back to dashboard</Button>
        </Link>
      </div>
    </div>
  );
}

