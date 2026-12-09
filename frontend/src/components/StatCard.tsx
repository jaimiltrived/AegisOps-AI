import React from "react";
import { LucideIcon } from "lucide-react";
import { StatusBadge } from "./StatusBadge";

interface StatCardProps {
  title: string;
  value: string | number;
  subtitle: string;
  icon: LucideIcon;
  isDemo?: boolean;
  statusLabel?: string;
  statusVariant?: "healthy" | "degraded" | "critical" | "demo" | "live";
}

export const StatCard: React.FC<StatCardProps> = ({
  title,
  value,
  subtitle,
  icon: Icon,
  isDemo = false,
  statusLabel,
  statusVariant,
}) => {
  return (
    <div className="rounded-xl border border-slate-800 bg-navy-800/80 p-5 transition-colors hover:border-slate-700">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-slate-400">
            {title}
          </p>
          <p className="mt-2 text-2xl font-semibold text-slate-100">{value}</p>
        </div>
        <div className="rounded-lg border border-slate-700/70 bg-navy-900 p-2.5 text-blue-400">
          <Icon className="h-5 w-5" />
        </div>
      </div>
      <div className="mt-4 flex items-center justify-between gap-2">
        <span className="text-xs text-slate-400">{subtitle}</span>
        {isDemo ? (
          <StatusBadge label="DEMO DATA" variant="demo" />
        ) : statusLabel ? (
          <StatusBadge label={statusLabel} variant={statusVariant || "live"} />
        ) : null}
      </div>
    </div>
  );
};
