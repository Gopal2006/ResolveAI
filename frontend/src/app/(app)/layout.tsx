import { AuthGuard } from "@/components/auth/auth-guard";
import { AppNav } from "@/components/layout/nav";
import { Suspense } from "react";
import { LoadingSpinner } from "@/components/ui/loading-spinner";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-screen items-center justify-center">
          <LoadingSpinner size="lg" />
        </div>
      }
    >
      <AuthGuard>
        <div className="flex min-h-screen bg-slate-50">
          <AppNav />
          <main className="flex-1 min-w-0 flex flex-col">
            {children}
          </main>
        </div>
      </AuthGuard>
    </Suspense>
  );
}

