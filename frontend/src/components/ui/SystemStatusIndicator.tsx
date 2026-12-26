import React from "react";

interface SystemStatusIndicatorProps {
  status: "healthy" | "degraded" | "unavailable" | "critical";
  label?: string;
}

const STYLES: Record<SystemStatusIndicatorProps["status"], { dot: string; text: string }> = {
  healthy: { dot: "bg-emerald-400", text: "text-emerald-300" },
  degraded: { dot: "bg-amber-400", text: "text-amber-300" },
  unavailable: { dot: "bg-slate-400", text: "text-slate-400" },
  critical: { dot: "bg-rose-400", text: "text-rose-300" },
};

export const SystemStatusIndicator: React.FC<SystemStatusIndicatorProps> = ({
  status,
  label,
}) => {
  const s = STYLES[status];
  return (
    <span className={`inline-flex items-center gap-1.5 text-xs font-medium ${s.text}`}>
      <span className={`h-2 w-2 rounded-full ${s.dot}`} />
      {label || status.toUpperCase()}
    </span>
  );
};
