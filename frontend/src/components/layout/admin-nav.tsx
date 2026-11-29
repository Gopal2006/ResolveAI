"use client";

import { cn } from "@/lib/utils";
import Link from "next/link";
import { usePathname } from "next/navigation";
import Image from "next/image";
import {
  LayoutDashboard,
  Users,
  BookOpen,
  Briefcase,
  ShieldCheck,
  LogOut,
  Menu,
  X,
  ChevronRight,
} from "@/components/icons";
import { useState } from "react";
import { useAuth } from "@/contexts/auth";

// Need Users and Briefcase icons — add them if not present in icons/index.tsx
// They are defined below if missing.

const adminNavItems = [
  { href: "/admin", label: "Overview", icon: LayoutDashboard, exact: true },
  { href: "/admin/users", label: "Users", icon: Users },
  { href: "/admin/legal-sources", label: "Legal Sources", icon: BookOpen },
  { href: "/admin/jobs", label: "Jobs", icon: Briefcase },
  { href: "/admin/audit", label: "Audit Log", icon: ShieldCheck },
];

function NavItem({
  href,
  label,
  icon: Icon,
  exact,
  onClick,
}: {
  href: string;
  label: string;
  icon: React.ComponentType<{ size?: number; className?: string }>;
  exact?: boolean;
  onClick?: () => void;
}) {
  const pathname = usePathname();
  const active = exact ? pathname === href : pathname.startsWith(href);
  return (
    <Link
      href={href}
      onClick={onClick}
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
}

export function AdminNav() {
  const { user, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);

  const initials =
    user?.display_name
      ?.split(" ")
      .map((n) => n[0])
      .join("")
      .toUpperCase()
      .slice(0, 2) ?? "A";

  const SidebarContent = ({ onClose }: { onClose?: () => void }) => (
    <>
      <div className="flex items-center gap-2.5 px-5 py-5 border-b border-slate-100">
        <Image
          src="/icon-192.png"
          alt="ResolveAI"
          width={32}
          height={32}
          className="rounded-lg"
        />
        <div className="min-w-0">
          <span className="font-semibold text-slate-900 block">ResolveAI</span>
          <span className="text-[10px] font-medium uppercase tracking-wider text-[#3730A3] bg-[#EEF2FF] px-1.5 py-0.5 rounded">
            Admin
          </span>
        </div>
        {onClose && (
          <button
            onClick={onClose}
            className="ml-auto p-1 text-slate-500 lg:hidden"
            aria-label="Close menu"
          >
            <X size={20} />
          </button>
        )}
      </div>

      <nav className="flex-1 px-3 py-4 space-y-0.5">
        {adminNavItems.map(({ href, label, icon, exact }) => (
          <NavItem
            key={href}
            href={href}
            label={label}
            icon={icon}
            exact={exact}
            onClick={onClose}
          />
        ))}
      </nav>

      <div className="border-t border-slate-100 p-3">
        <div className="flex items-center gap-3 px-2 py-2 mb-1">
          <div className="flex h-8 w-8 items-center justify-center rounded-full bg-[#EEF2FF] text-[#3730A3] text-xs font-semibold shrink-0">
            {initials}
          </div>
          <div className="min-w-0">
            <p className="text-sm font-medium text-slate-900 truncate">
              {user?.display_name ?? "Admin"}
            </p>
            <p className="text-xs text-slate-500 truncate">{user?.email}</p>
          </div>
        </div>
        <Link
          href="/dashboard"
          className="flex w-full items-center gap-2 rounded-md px-3 py-2 text-sm text-slate-600 hover:bg-slate-50 hover:text-slate-900 transition-colors mb-0.5"
          onClick={onClose}
        >
          <LayoutDashboard size={15} />
          Back to App
        </Link>
        <button
          onClick={() => {
            onClose?.();
            void logout();
          }}
          className="flex w-full items-center gap-2 rounded-md px-3 py-2 text-sm text-slate-600 hover:bg-slate-50 hover:text-slate-900 transition-colors"
        >
          <LogOut size={15} />
          Sign out
        </button>
      </div>
    </>
  );

  return (
    <>
      {/* Desktop sidebar */}
      <aside className="hidden lg:flex flex-col w-60 min-h-screen border-r border-slate-200 bg-white">
        <SidebarContent />
      </aside>

      {/* Mobile header */}
      <header className="lg:hidden flex items-center justify-between px-4 py-3 border-b border-slate-200 bg-white">
        <Link href="/admin" className="flex items-center gap-2">
          <Image
            src="/icon-192.png"
            alt="ResolveAI"
            width={28}
            height={28}
            className="rounded-lg"
          />
          <span className="font-semibold text-slate-900">Admin</span>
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
            <SidebarContent onClose={() => setMobileOpen(false)} />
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

export function AdminBreadcrumb({ items }: { items: BreadcrumbItem[] }) {
  return (
    <nav aria-label="Breadcrumb" className="flex items-center gap-1 text-sm text-slate-500">
      {items.map((item, i) => (
        <span key={i} className="flex items-center gap-1">
          {i > 0 && <ChevronRight size={14} className="text-slate-300" />}
          {item.href ? (
            <Link href={item.href} className="hover:text-slate-700 transition-colors">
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

