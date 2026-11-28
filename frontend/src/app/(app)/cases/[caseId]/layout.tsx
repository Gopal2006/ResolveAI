import { CaseTabNav } from "@/components/layout/case-tabs";

interface CaseLayoutProps {
  children: React.ReactNode;
  params: Promise<{ caseId: string }>;
}

export default async function CaseDetailLayout({
  children,
  params,
}: CaseLayoutProps) {
  const { caseId } = await params;

  return (
    <div className="flex flex-col min-h-full">
      {/* Case sub-nav */}
      <div className="bg-white border-b border-slate-200 px-6 lg:px-8">
        <div className="max-w-5xl mx-auto">
          <CaseTabNav caseId={caseId} />
        </div>
      </div>

      {/* Page content */}
      <div className="flex-1 p-6 lg:p-8">
        <div className="max-w-5xl mx-auto">{children}</div>
      </div>
    </div>
  );
}
