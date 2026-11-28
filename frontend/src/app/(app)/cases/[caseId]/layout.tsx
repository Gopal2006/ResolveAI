import Link from "next/link";
import { FileText, Clock, Sparkles, FileEdit, ArrowLeft } from "lucide-react";
import { cn } from "@/lib/utils";

interface CaseLayoutProps {
  children: React.ReactNode;
  params: Promise<{ caseId: string }>;
}

export default async function CaseDetailLayout({
  children,
  params,
}: CaseLayoutProps) {
  const { caseId } = await params;

  const tabs = [
    { href: `/cases/${caseId}`, label: "Overview", icon: FileText },
    { href: `/cases/${caseId}/documents`, label: "Documents", icon: FileText },
    { href: `/cases/${caseId}/timeline`, label: "Timeline", icon: Clock },
    { href: `/cases/${caseId}/analysis`, label: "Analysis", icon: Sparkles },
    { href: `/cases/${caseId}/drafts`, label: "Drafts", icon: FileEdit },
  ];

  return (
    <div className="flex flex-col min-h-full">
      {/* Case sub-nav */}
      <div className="bg-white border-b border-slate-200 px-6 lg:px-8">
        <div className="max-w-5xl mx-auto">
          <div className="pt-4 pb-0">
            <Link
              href="/cases"
              className="flex items-center gap-1.5 text-xs text-slate-500 hover:text-slate-700 mb-3 w-fit"
            >
              <ArrowLeft size={13} />
              All cases
            </Link>
          </div>
          <nav className="-mb-px flex gap-1 overflow-x-auto">
            {tabs.map(({ href, label, icon: Icon }) => (
              <CaseTabLink key={href} href={href} label={label} Icon={Icon} caseId={caseId} />
            ))}
          </nav>
        </div>
      </div>

      {/* Page content */}
      <div className="flex-1 p-6 lg:p-8">
        <div className="max-w-5xl mx-auto">{children}</div>
      </div>
    </div>
  );
}

function CaseTabLink({
  href,
  label,
  Icon,
  caseId,
}: {
  href: string;
  label: string;
  Icon: React.ComponentType<{ size?: number; className?: string }>;
  caseId: string;
}) {
  // Client-side active detection would need "use client" — keep this server-rendered
  // and use CSS or a client wrapper. For simplicity, all tabs are rendered as links.
  return (
    <Link
      href={href}
      className={cn(
        "flex items-center gap-1.5 px-3 py-3 text-sm font-medium border-b-2 transition-colors whitespace-nowrap",
        "text-slate-500 border-transparent hover:text-slate-900 hover:border-slate-300",
      )}
    >
      <Icon size={14} />
      {label}
    </Link>
  );
}

