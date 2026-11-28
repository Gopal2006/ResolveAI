import { cn } from "@/lib/utils";
import { cva, type VariantProps } from "class-variance-authority";

const badgeVariants = cva(
  "inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium",
  {
    variants: {
      variant: {
        default: "bg-slate-100 text-slate-700",
        blue: "bg-[#EEF2FF] text-[#3730A3] ring-1 ring-[#3730A3]/20",
        green: "bg-green-50 text-green-700 ring-1 ring-green-200",
        amber: "bg-amber-50 text-amber-700 ring-1 ring-amber-200",
        red: "bg-red-50 text-red-700 ring-1 ring-red-200",
        purple: "bg-purple-50 text-purple-700 ring-1 ring-purple-200",
        slate: "bg-slate-100 text-slate-600 ring-1 ring-slate-200",
      },
    },
    defaultVariants: {
      variant: "default",
    },
  },
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

export function Badge({ className, variant, ...props }: BadgeProps) {
  return (
    <span className={cn(badgeVariants({ variant }), className)} {...props} />
  );
}

