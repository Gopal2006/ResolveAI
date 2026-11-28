import Link from "next/link";
import { Scale } from "lucide-react";

export function PublicNav() {
  return (
    <header className="sticky top-0 z-40 border-b border-slate-200 bg-white/95 backdrop-blur-sm">
      <div className="mx-auto max-w-6xl flex items-center justify-between px-6 py-4">
        <Link href="/" className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-md bg-blue-600">
            <Scale size={16} className="text-white" />
          </div>
          <span className="font-semibold text-slate-900 text-lg">ResolveAI</span>
        </Link>
        <nav className="hidden md:flex items-center gap-6">
          <Link href="/#how-it-works" className="text-sm text-slate-600 hover:text-slate-900 transition-colors">
            How it works
          </Link>
          <Link href="/#privacy" className="text-sm text-slate-600 hover:text-slate-900 transition-colors">
            Privacy
          </Link>
        </nav>
        <div className="flex items-center gap-3">
          <Link
            href="/login"
            className="text-sm font-medium text-slate-700 hover:text-slate-900"
          >
            Sign in
          </Link>
          <Link
            href="/register"
            className="rounded-md bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 transition-colors"
          >
            Get started
          </Link>
        </div>
      </div>
    </header>
  );
}

export function PublicFooter() {
  return (
    <footer className="border-t border-slate-200 bg-slate-50 mt-auto">
      <div className="mx-auto max-w-6xl px-6 py-10">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <div className="flex h-6 w-6 items-center justify-center rounded bg-blue-600">
                <Scale size={12} className="text-white" />
              </div>
              <span className="font-semibold text-slate-900">ResolveAI</span>
            </div>
            <p className="text-sm text-slate-500 max-w-xs">
              Evidence-first consumer rights assistance for India.
            </p>
          </div>
          <div className="text-xs text-slate-400 space-y-1">
            <p>
              ResolveAI is an information and case-preparation tool.
            </p>
            <p>
              It is not a law firm and does not provide legal advice.
            </p>
            <p>Always review generated content before use.</p>
          </div>
        </div>
        <div className="mt-8 border-t border-slate-200 pt-6 text-xs text-slate-400">
          © 2026 ResolveAI. Built for Indian consumers.
        </div>
      </div>
    </footer>
  );
}

