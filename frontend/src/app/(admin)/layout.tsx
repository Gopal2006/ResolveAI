import { AdminGuard } from "@/components/auth/admin-guard";
import { AdminNav } from "@/components/layout/admin-nav";
import { Suspense } from "react";
import { LoadingSpinner } from "@/components/ui/loading-spinner";

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-screen items-center justify-center">
          <LoadingSpinner size="lg" />
        </div>
      }
    >
      <AdminGuard>
        <div className="flex min-h-screen bg-slate-50">
          <AdminNav />
          <main className="flex-1 min-w-0 flex flex-col">{children}</main>
        </div>
      </AdminGuard>
    </Suspense>
  );
}

