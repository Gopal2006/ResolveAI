"use client";

import React, {
  createContext,
  useCallback,
  useContext,
  useState,
} from "react";
import { CheckCircle2, AlertCircle, AlertTriangle, Info, X } from "@/components/icons";
import { cn } from "@/lib/utils";

type ToastVariant = "success" | "error" | "warning" | "info";

interface ToastItem {
  id: string;
  title?: string;
  message: string;
  variant: ToastVariant;
}

interface ToastContextValue {
  toast: (opts: { title?: string; message: string; variant?: ToastVariant }) => void;
  success: (message: string, title?: string) => void;
  error: (message: string, title?: string) => void;
  info: (message: string, title?: string) => void;
  warning: (message: string, title?: string) => void;
}

const ToastContext = createContext<ToastContextValue | null>(null);

const variantStyles: Record<
  ToastVariant,
  { wrapper: string; icon: React.ReactNode }
> = {
  success: {
    wrapper: "border-green-200 bg-green-50 text-green-900",
    icon: <CheckCircle2 size={16} className="text-green-600 shrink-0 mt-0.5" />,
  },
  error: {
    wrapper: "border-red-200 bg-red-50 text-red-900",
    icon: <AlertCircle size={16} className="text-red-600 shrink-0 mt-0.5" />,
  },
  warning: {
    wrapper: "border-amber-200 bg-amber-50 text-amber-900",
    icon: <AlertTriangle size={16} className="text-amber-600 shrink-0 mt-0.5" />,
  },
  info: {
    wrapper: "border-blue-200 bg-blue-50 text-blue-900",
    icon: <Info size={16} className="text-blue-600 shrink-0 mt-0.5" />,
  },
};

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [toasts, setToasts] = useState<ToastItem[]>([]);

  const dismiss = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const toast = useCallback(
    ({
      title,
      message,
      variant = "info",
    }: {
      title?: string;
      message: string;
      variant?: ToastVariant;
    }) => {
      const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
      setToasts((prev) => [...prev.slice(-4), { id, title, message, variant }]);
      setTimeout(() => {
        dismiss(id);
      }, 4500);
    },
    [dismiss],
  );

  const success = useCallback(
    (message: string, title?: string) => toast({ message, title, variant: "success" }),
    [toast],
  );
  const error = useCallback(
    (message: string, title?: string) => toast({ message, title, variant: "error" }),
    [toast],
  );
  const info = useCallback(
    (message: string, title?: string) => toast({ message, title, variant: "info" }),
    [toast],
  );
  const warning = useCallback(
    (message: string, title?: string) => toast({ message, title, variant: "warning" }),
    [toast],
  );

  return (
    <ToastContext.Provider value={{ toast, success, error, info, warning }}>
      {children}
      <div
        aria-live="polite"
        aria-label="Notifications"
        className="fixed bottom-4 right-4 z-50 flex flex-col gap-2 w-full max-w-sm px-4 sm:px-0 pointer-events-none"
      >
        {toasts.map((t) => {
          const style = variantStyles[t.variant];
          return (
            <div
              key={t.id}
              role="status"
              className={cn(
                "pointer-events-auto flex items-start gap-2.5 rounded-lg border p-3.5 shadow-md text-sm",
                style.wrapper,
              )}
            >
              {style.icon}
              <div className="flex-1 min-w-0">
                {t.title && <p className="font-semibold text-xs mb-0.5">{t.title}</p>}
                <p className="text-xs leading-relaxed">{t.message}</p>
              </div>
              <button
                type="button"
                onClick={() => dismiss(t.id)}
                className="p-0.5 rounded opacity-70 hover:opacity-100 transition-opacity"
                aria-label="Dismiss notification"
              >
                <X size={14} />
              </button>
            </div>
          );
        })}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast(): ToastContextValue {
  const ctx = useContext(ToastContext);
  if (!ctx) {
    throw new Error("useToast must be used within a ToastProvider");
  }
  return ctx;
}

