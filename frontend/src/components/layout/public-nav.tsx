"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { Menu, X } from "lucide-react";
import Image from "next/image";

const navLinks = [
  { href: "/#how-it-works", label: "How it works" },
  { href: "/#features", label: "Features" },
  { href: "/#trust", label: "About" },
  { href: "/#faq", label: "FAQ" },
];

export function PublicNav() {
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    if (!mobileOpen) return;
    document.body.style.overflow = "hidden";
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") setMobileOpen(false);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => {
      document.body.style.overflow = "";
      window.removeEventListener("keydown", onKeyDown);
    };
  }, [mobileOpen]);

  return (
    <>
      <header className="sticky top-0 z-40 border-b border-slate-200 bg-white">
      <div className="mx-auto max-w-6xl flex items-center justify-between px-6 py-3.5">
        <Link href="/" className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#3730A3]">
            <Image src="/favicon-32x32.png" alt="ResolveAI" width={20} height={20} className="rounded-sm" />
          </div>
          <span className="font-semibold text-slate-900 text-lg">ResolveAI</span>
        </Link>

        <nav aria-label="Primary" className="hidden md:flex items-center gap-7">
          {navLinks.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className="text-sm font-medium text-slate-600 hover:text-slate-900 transition-colors"
            >
              {item.label}
            </Link>
          ))}
        </nav>

        <div className="hidden md:flex items-center gap-4">
          <Link
            href="/login"
            className="text-sm font-medium text-slate-700 hover:text-slate-900 transition-colors"
          >
            Login
          </Link>
          <Link
            href="/register"
            className="rounded-lg bg-[#3730A3] px-4 py-2 text-sm font-semibold text-white hover:bg-[#312E81] transition-colors"
          >
            Get started
          </Link>
        </div>

        <button
          type="button"
          onClick={() => setMobileOpen((prev) => !prev)}
          className="md:hidden inline-flex h-10 w-10 items-center justify-center rounded-lg text-slate-700 hover:bg-slate-100 transition-colors"
          aria-label={mobileOpen ? "Close menu" : "Open menu"}
          aria-expanded={mobileOpen}
        >
          {mobileOpen ? <X size={20} /> : <Menu size={20} />}
        </button>
      </div>

      </header>

      {/* Full-screen mobile navigation panel */}
      {mobileOpen && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Mobile navigation"
          className="md:hidden fixed inset-0 z-50 bg-white flex flex-col overflow-y-auto"
        >
          <div className="flex items-center justify-between px-6 py-3.5 border-b border-slate-200">
            <Link
              href="/"
              onClick={() => setMobileOpen(false)}
              className="flex items-center gap-2.5"
            >
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#3730A3]">
                <Image src="/favicon-32x32.png" alt="ResolveAI" width={20} height={20} className="rounded-sm" />
              </div>
              <span className="font-semibold text-slate-900 text-lg">ResolveAI</span>
            </Link>
            <button
              type="button"
              onClick={() => setMobileOpen(false)}
              className="inline-flex h-10 w-10 items-center justify-center rounded-lg text-slate-700 hover:bg-slate-100 transition-colors"
              aria-label="Close menu"
            >
              <X size={20} />
            </button>
          </div>

          <div className="px-6 py-6 flex flex-col gap-6">
            <nav aria-label="Mobile" className="flex flex-col gap-1">
              {navLinks.map((item) => (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setMobileOpen(false)}
                  className="rounded-lg px-3 py-3 text-base font-medium text-slate-900 hover:bg-slate-50 transition-colors"
                >
                  {item.label}
                </Link>
              ))}
            </nav>

            <div className="flex flex-col gap-3 pt-6 border-t border-slate-200">
              <Link
                href="/register"
                onClick={() => setMobileOpen(false)}
                className="w-full rounded-lg bg-[#3730A3] px-4 py-3 text-center text-sm font-semibold text-white hover:bg-[#312E81] transition-colors"
              >
                Get started
              </Link>
              <Link
                href="/login"
                onClick={() => setMobileOpen(false)}
                className="w-full rounded-lg border border-slate-200 bg-white px-4 py-3 text-center text-sm font-semibold text-slate-800 hover:bg-slate-50 transition-colors"
              >
                Login
              </Link>
            </div>
          </div>
        </div>
      )}
    </>
  );
}

export function PublicFooter() {
  return (
    <footer className="border-t border-slate-200 bg-slate-50 mt-auto">
      <div className="mx-auto max-w-6xl px-6 py-12">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          <div>
            <div className="flex items-center gap-2 mb-3">
              <div className="flex h-6 w-6 items-center justify-center rounded bg-[#3730A3]">
                <Image src="/favicon-32x32.png" alt="ResolveAI" width={16} height={16} className="rounded-sm" />
              </div>
              <span className="font-semibold text-slate-900">ResolveAI</span>
            </div>
            <p className="text-sm text-slate-600 max-w-xs leading-relaxed">
              Consumer rights guidance and complaint preparation built for everyday consumers.
            </p>
          </div>

          <div className="grid grid-cols-2 gap-6 text-sm">
            <div className="space-y-2.5">
              <p className="font-semibold text-slate-900 text-xs uppercase tracking-wider">
                Product
              </p>
              <ul className="space-y-2 text-slate-600">
                <li>
                  <Link href="/#how-it-works" className="hover:text-slate-900 transition-colors">
                    How it works
                  </Link>
                </li>
                <li>
                  <Link href="/#features" className="hover:text-slate-900 transition-colors">
                    Features
                  </Link>
                </li>
                <li>
                  <Link href="/#trust" className="hover:text-slate-900 transition-colors">
                    About
                  </Link>
                </li>
                <li>
                  <Link href="/#faq" className="hover:text-slate-900 transition-colors">
                    FAQ
                  </Link>
                </li>
              </ul>
            </div>
            <div className="space-y-2.5">
              <p className="font-semibold text-slate-900 text-xs uppercase tracking-wider">
                Account
              </p>
              <ul className="space-y-2 text-slate-600">
                <li>
                  <Link href="/login" className="hover:text-slate-900 transition-colors">
                    Login
                  </Link>
                </li>
                <li>
                  <Link href="/register" className="hover:text-slate-900 transition-colors">
                    Get started
                  </Link>
                </li>
              </ul>
            </div>
          </div>

          <div className="text-xs text-slate-500 space-y-1.5 leading-relaxed">
            <p className="font-semibold text-slate-700">Important notice</p>
            <p>
              ResolveAI is an information and case preparation tool. It is not a law firm, lawyer, or government portal, and does not provide legal advice.
            </p>
            <p>Always review generated drafts before sending or submitting.</p>
          </div>
        </div>

        <div className="mt-10 border-t border-slate-200 pt-6 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs text-slate-500">
          <span>© 2026 ResolveAI. Built for Indian consumers.</span>
          <span>Information and preparation assistance only.</span>
        </div>
      </div>
    </footer>
  );
}
