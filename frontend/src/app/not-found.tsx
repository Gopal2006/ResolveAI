import Link from "next/link";
import { Scale, ArrowLeft } from "lucide-react";

export default function NotFound() {
  return (
    <div className="min-h-screen bg-slate-50 flex flex-col items-center justify-center px-4 text-center">
      <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-blue-600 mb-6">
        <Scale size={22} className="text-white" />
      </div>
      <p className="text-xs font-semibold uppercase tracking-wider text-blue-600 mb-2">
        404 — Page not found
      </p>
      <h1 className="text-2xl font-bold text-slate-900 mb-2">
        We couldn&apos;t find that page
      </h1>
      <p className="text-sm text-slate-500 max-w-md mb-8">
        The case or page you are looking for may have been moved, deleted, or
        you may not have access to it.
      </p>
      <div className="flex flex-wrap gap-3 justify-center">
        <Link
          href="/dashboard"
          className="inline-flex items-center gap-2 rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 transition-colors"
        >
          <ArrowLeft size={15} />
          Go to dashboard
        </Link>
        <Link
          href="/"
          className="inline-flex items-center gap-2 rounded-md border border-slate-200 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 transition-colors"
        >
          Home
        </Link>
      </div>
    </div>
  );
}

