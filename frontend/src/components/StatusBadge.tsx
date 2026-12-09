import React from "react";

type StatusVariant = "healthy" | "degraded" | "critical" | "demo" | "live";

interface StatusBadgeProps {
  label: string;
  variant?: StatusVariant;
}

const VARIANT_STYLES: Record<StatusVariant, string> = {
  healthy: "bg-emerald-500/10 text-emerald-400 border-emerald-500/30",
  degraded: "bg-amber-500/10 text-amber-400 border-amber-500/30",
  critical: "bg-rose-500/10 text-rose-400 border-rose-500/30",
  demo: "bg-violet-500/15 text-violet-300 border-violet-500/30",
  live: "bg-blue-500/15 text-blue-300 border-blue-500/30",
};

const DOT_STYLES: Record<StatusVariant, string> = {
  healthy: "bg-emerald-400",
  degraded: "bg-amber-400",
  critical: "bg-rose-400",
  demo: "bg-violet-400",
  live: "bg-blue-400",
};

export const StatusBadge: React.FC<StatusBadgeProps> = ({
  label,
  variant = "healthy",
}) => {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${VARIANT_STYLES[variant]}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${DOT_STYLES[variant]}`} />
      {label}
    </span>
  );
};
