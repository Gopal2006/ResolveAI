"use client";

import { useEffect } from "react";
import { AlertCircle, RefreshCw } from "@/components/icons";
import { Button } from "@/components/ui/button";

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    // Log error digest only, never sensitive payloads
    console.error("Application error:", error.digest ?? error.message);
  }, [error]);

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col items-center justify-center px-4 text-center">
      <div className="flex h-12 w-12 items-center justify-center rounded-full bg-red-50 border border-red-100 mb-4">
        <AlertCircle size={22} className="text-red-600" />
      </div>
      <h1 className="text-xl font-bold text-slate-900 mb-2">
        Something went wrong
      </h1>
      <p className="text-sm text-slate-500 max-w-md mb-6">
        An unexpected error occurred while rendering this page. Your case data
        is safe.
      </p>
      <Button onClick={() => reset()}>
        <RefreshCw size={15} />
        Try again
      </Button>
    </div>
  );
}

