"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { FileText, Clock, Sparkles, FileEdit } from "@/components/icons";
import { cn } from "@/lib/utils";
import { Breadcrumb } from "@/components/layout/nav";

export function CaseTabNav({ caseId }: { caseId: string }) {
  const pathname = usePathname();

  const tabs = [
    { href: `/cases/${caseId}`, label: "Overview", icon: FileText, exact: true },
    { href: `/cases/${caseId}/documents`, label: "Documents", icon: FileText },
    { href: `/cases/${caseId}/timeline`, label: "Timeline", icon: Clock },
    { href: `/cases/${caseId}/analysis`, label: "Analysis", icon: Sparkles },
    { href: `/cases/${caseId}/drafts`, label: "Drafts", icon: FileEdit },
  ];

  const activeTab = tabs.find((t) =>
    t.exact ? pathname === t.href : pathname.startsWith(t.href),
  );

  const breadcrumbItems = [
    { label: "Dashboard", href: "/dashboard" },
    { label: "Cases", href: "/cases" },
    ...(activeTab && !activeTab.exact
      ? [
          { label: "Case", href: `/cases/${caseId}` },
          { label: activeTab.label },
        ]
      : [{ label: "Case Overview" }]),
  ];

  return (
    <>
      <div className="pt-4 pb-2">
        <Breadcrumb items={breadcrumbItems} />
      </div>
      <nav aria-label="Case sections" className="-mb-px flex gap-1 overflow-x-auto">
        {tabs.map(({ href, label, icon: Icon, exact }) => {
          const isActive = exact
            ? pathname === href
            : pathname.startsWith(href);
          return (
            <Link
              key={href}
              href={href}
              aria-current={isActive ? "page" : undefined}
              className={cn(
                "flex items-center gap-1.5 px-3 py-3 text-sm font-medium border-b-2 transition-colors whitespace-nowrap",
                isActive
                  ? "text-blue-600 border-blue-600"
                  : "text-slate-500 border-transparent hover:text-slate-900 hover:border-slate-300",
              )}
            >
              <Icon size={14} />
              {label}
            </Link>
          );
        })}
      </nav>
    </>
  );
}

