import Link from "next/link";
import { ArrowLeft, FileQuestion } from "@/components/icons";
import { PublicNav, PublicFooter } from "@/components/layout/public-nav";

export default function NotFound() {
  return (
    <div className="min-h-screen flex flex-col bg-[#F8FAFC] text-[#111827]">
      <PublicNav />

      <main className="flex-1 flex items-center justify-center px-6 py-20">
        <div className="w-full max-w-lg rounded-2xl border border-slate-200 bg-white p-8 md:p-10 text-center">
          <div className="mx-auto mb-5 flex h-12 w-12 items-center justify-center rounded-xl bg-[#EEF2FF] text-[#3730A3]">
            <FileQuestion size={22} />
          </div>

          <p className="inline-block rounded-md bg-[#EEF2FF] px-2.5 py-1 text-xs font-mono font-semibold text-[#3730A3] mb-3">
            404 · Page not found
          </p>

          <h1 className="text-2xl md:text-3xl font-semibold text-slate-900 [text-wrap:balance] mb-3">
            We could not find that page
          </h1>

          <p className="text-sm md:text-base text-slate-600 leading-relaxed [text-wrap:pretty] mb-8">
            The case or page you are looking for may have been moved, deleted, or the link may be incorrect.
          </p>

          <div className="flex flex-wrap items-center justify-center gap-3">
            <Link
              href="/"
              className="inline-flex items-center justify-center gap-2 rounded-lg bg-[#3730A3] px-5 py-2.5 text-sm font-semibold text-white hover:bg-[#312E81] transition-colors"
            >
              <ArrowLeft size={16} />
              Back to home
            </Link>
            <Link
              href="/dashboard"
              className="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-200 bg-white px-5 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50 transition-colors"
            >
              Open my cases
            </Link>
          </div>
        </div>
      </main>

      <PublicFooter />
    </div>
  );
}
