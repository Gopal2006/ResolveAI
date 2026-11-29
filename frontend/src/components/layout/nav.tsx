"use client";

import { cn } from "@/lib/utils";
import Link from "next/link";
import { usePathname } from "next/navigation";
import Image from "next/image";
import {
  LayoutDashboard,
  FolderOpen,
  LogOut,
  Menu,
  X,
  ChevronRight,
  FileText,
  Clock,
  Sparkles,
  Plus,
  ShieldCheck,
} from "@/components/icons";
import { useState } from "react";
import { useAuth } from "@/contexts/auth";

const navItems = [
  { href: "/dashboard", label: "Home", icon: LayoutDashboard },
  { href: "/cases", label: "My cases", icon: FolderOpen },
];

const caseNavItems = [
  { href: "documents", label: "Documents", icon: FileText },
  { href: "timeline", label: "Timeline", icon: Clock },
  { href: "analysis", label: "AI Analysis", icon: Sparkles },
  { href: "drafts", label: "Drafts", icon: FileText },
];

export function AppNav() {
  const { user, logout } = useAuth();
  const isAdmin = user?.role === "admin";
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);

  const initials = user?.display_name
    ?.split(" ")
    .map((n) => n[0])
    .join("")
    .toUpperCase()
    .slice(0, 2) ?? "U";

  return (
    <>
      {/* Desktop sidebar */}
      <aside className="hidden lg:flex flex-col w-60 min-h-screen border-r border-slate-200 bg-white">
        <div className="flex items-center gap-2.5 px-5 py-5 border-b border-slate-100">
          <Image src="/icon-192.png" alt="ResolveAI" width={32} height={32} className="rounded-lg" />
          <span className="font-semibold text-slate-900">ResolveAI</span>
        </div>

        <div className="px-3 pt-4 pb-2">
          <Link
            href="/cases/new"
            className="flex w-full items-center justify-center gap-2 rounded-lg bg-[#3730A3] px-3 py-2.5 text-sm font-medium text-white hover:bg-[#312E81] transition-colors"
          >
            <Plus size={16} />
            New complaint
          </Link>
        </div>

        <nav className="flex-1 px-3 py-2 space-y-0.5">
          {navItems.map(({ href, label, icon: Icon }) => {
            const active =
              href === "/dashboard"
                ? pathname === "/dashboard"
                : pathname.startsWith(href);
            return (
              <Link
                key={href}
                href={href}
                className={cn(
                  "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                  active
                    ? "bg-[#EEF2FF] text-[#3730A3]"
                    : "text-slate-600 hover:bg-slate-50 hover:text-slate-900",
                )}
              >
                <Icon size={16} />
                {label}
              </Link>
            );
          })}
        </nav>

        <div className="border-t border-slate-100 p-3">
          <div className="flex items-center gap-3 px-2 py-2 mb-1">
            <div className="flex h-8 w-8 items-center justify-center rounded-full bg-[#EEF2FF] text-[#3730A3] text-xs font-semibold">
              {initials}
            </div>
            <div className="min-w-0">
              <p className="text-sm font-medium text-slate-900 truncate">
                {user?.display_name ?? "User"}
              </p>
              <p className="text-xs text-slate-500 truncate">{user?.email}</p>
            </div>
          </div>
          {isAdmin && (
            <Link
              href="/admin"
              className="flex w-full items-center gap-2 rounded-md px-3 py-2 text-sm text-[#3730A3] hover:bg-[#EEF2FF] transition-colors mb-0.5"
            >
              <ShieldCheck size={15} />
              Admin panel
            </Link>
          )}
          <button
            onClick={() => logout()}
            className="flex w-full items-center gap-2 rounded-md px-3 py-2 text-sm text-slate-600 hover:bg-slate-50 hover:text-slate-900 transition-colors"
          >
            <LogOut size={15} />
            Sign out
          </button>
        </div>
      </aside>

      {/* Mobile header */}
      <header className="lg:hidden flex items-center justify-between px-4 py-3 border-b border-slate-200 bg-white">
        <Link href="/dashboard" className="flex items-center gap-2">
          <Image src="/icon-192.png" alt="ResolveAI" width={28} height={28} className="rounded-lg" />
          <span className="font-semibold text-slate-900">ResolveAI</span>
        </Link>
        <button
          onClick={() => setMobileOpen(true)}
          className="p-2 text-slate-600"
          aria-label="Open menu"
        >
          <Menu size={20} />
        </button>
      </header>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="lg:hidden fixed inset-0 z-50">
          <div
            className="absolute inset-0 bg-black/40"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative flex flex-col w-72 max-w-full h-full bg-white">
            <div className="flex items-center justify-between px-5 py-4 border-b border-slate-100">
              <div className="flex items-center gap-2.5">
                <Image src="/icon-192.png" alt="ResolveAI" width={32} height={32} className="rounded-lg" />
                <span className="font-semibold text-slate-900">ResolveAI</span>
              </div>
              <button
                onClick={() => setMobileOpen(false)}
                className="p-1 text-slate-500"
                aria-label="Close menu"
              >
                <X size={20} />
              </button>
            </div>
            <div className="px-3 pt-4 pb-2">
              <Link
                href="/cases/new"
                onClick={() => setMobileOpen(false)}
                className="flex w-full items-center justify-center gap-2 rounded-lg bg-[#3730A3] px-3 py-2.5 text-sm font-medium text-white hover:bg-[#312E81] transition-colors"
              >
                <Plus size={16} />
                New complaint
              </Link>
            </div>
            <nav className="flex-1 px-3 py-2 space-y-0.5">
              {navItems.map(({ href, label, icon: Icon }) => {
                const active =
                  href === "/dashboard"
                    ? pathname === "/dashboard"
                    : pathname.startsWith(href);
                return (
                  <Link
                    key={href}
                    href={href}
                    onClick={() => setMobileOpen(false)}
                    className={cn(
                      "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium",
                      active
                        ? "bg-[#EEF2FF] text-[#3730A3]"
                        : "text-slate-600 hover:bg-slate-50",
                    )}
                  >
                    <Icon size={16} />
                    {label}
                  </Link>
                );
              })}
            </nav>
            <div className="border-t border-slate-100 p-4">
              <button
                onClick={() => {
                  logout();
                  setMobileOpen(false);
                }}
                className="flex items-center gap-2 text-sm text-slate-600"
              >
                <LogOut size={15} />
                Sign out
              </button>
            </div>
          </aside>
        </div>
      )}
    </>
  );
}

interface BreadcrumbItem {
  label: string;
  href?: string;
}

export function Breadcrumb({ items }: { items: BreadcrumbItem[] }) {
  return (
    <nav aria-label="Breadcrumb" className="flex items-center gap-1 text-sm text-slate-500">
      {items.map((item, i) => (
        <span key={i} className="flex items-center gap-1">
          {i > 0 && <ChevronRight size={14} className="text-slate-300" />}
          {item.href ? (
            <Link
              href={item.href}
              className="hover:text-slate-700 transition-colors"
            >
              {item.label}
            </Link>
          ) : (
            <span className="text-slate-800 font-medium">{item.label}</span>
          )}
        </span>
      ))}
    </nav>
  );
}

export { caseNavItems };

