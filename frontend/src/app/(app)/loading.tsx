import { LoadingSpinner } from "@/components/ui/loading-spinner";

export default function AppLoading() {
  return (
    <div className="flex-1 flex items-center justify-center py-24">
      <LoadingSpinner size="lg" />
    </div>
  );
}

