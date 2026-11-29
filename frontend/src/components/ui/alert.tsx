import { cn } from "@/lib/utils";
import { AlertCircle, Info, CheckCircle2, AlertTriangle } from "@/components/icons";

type AlertVariant = "info" | "success" | "warning" | "error";

const styles: Record<
  AlertVariant,
  { wrapper: string; icon: string; IconComponent: React.ComponentType<{ size?: number; className?: string }> }
> = {
  info: {
    wrapper: "bg-blue-50 border-blue-200 text-blue-800",
    icon: "text-blue-500",
    IconComponent: Info,
  },
  success: {
    wrapper: "bg-green-50 border-green-200 text-green-800",
    icon: "text-green-500",
    IconComponent: CheckCircle2,
  },
  warning: {
    wrapper: "bg-amber-50 border-amber-200 text-amber-800",
    icon: "text-amber-500",
    IconComponent: AlertTriangle,
  },
  error: {
    wrapper: "bg-red-50 border-red-200 text-red-800",
    icon: "text-red-500",
    IconComponent: AlertCircle,
  },
};

interface AlertProps {
  variant?: AlertVariant;
  title?: string;
  children: React.ReactNode;
  className?: string;
}

export function Alert({
  variant = "info",
  title,
  children,
  className,
}: AlertProps) {
  const { wrapper, icon, IconComponent } = styles[variant];
  return (
    <div
      role="alert"
      className={cn("flex gap-3 rounded-md border p-4", wrapper, className)}
    >
      <IconComponent size={18} className={cn("mt-0.5 shrink-0", icon)} />
      <div className="flex-1 text-sm">
        {title && <p className="font-medium mb-1">{title}</p>}
        <div>{children}</div>
      </div>
    </div>
  );
}

