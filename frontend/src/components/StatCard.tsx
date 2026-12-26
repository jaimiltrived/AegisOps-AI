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
  sparkline?: number[];
}

export const StatCard: React.FC<StatCardProps> = ({
  title,
  value,
  subtitle,
  icon: Icon,
  isDemo = false,
  statusLabel,
  statusVariant,
  sparkline,
}) => {
  const accentColor =
    statusVariant === "critical"
      ? "#F87171"
      : statusVariant === "degraded"
      ? "#FBBF24"
      : statusVariant === "healthy"
      ? "#34D399"
      : "#38BDF8";

  const pts = sparkline && sparkline.length > 1 ? sparkline : [24, 32, 28, 40, 36, 48];
  const max = Math.max(...pts, 1);
  const min = Math.min(...pts, 0);
  const span = Math.max(max - min, 1);
  const polyline = pts
    .map((v, i) => {
      const x = (i / (pts.length - 1)) * 100;
      const y = 24 - ((v - min) / span) * 20;
      return `${x},${y}`;
    })
    .join(" ");

  return (
    <div className="group relative overflow-hidden rounded-xl border border-slate-800/90 bg-gradient-to-b from-navy-800/90 to-navy-900/95 p-5 transition-all hover:border-blue-500/40 hover:shadow-lg hover:shadow-blue-500/5">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            {title}
          </p>
          <p className="mt-2 text-2xl font-bold tracking-tight text-slate-100">{value}</p>
        </div>
        <div className="rounded-lg border border-slate-700/70 bg-navy-950/90 p-2.5 text-cyan-400">
          <Icon className="h-5 w-5" />
        </div>
      </div>

      <svg
        viewBox="0 0 100 28"
        preserveAspectRatio="none"
        className="mt-3 h-7 w-full opacity-75"
        aria-hidden="true"
      >
        <polyline
          fill="none"
          stroke={accentColor}
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          points={polyline}
        />
      </svg>

      <div className="mt-2 flex items-center justify-between gap-2">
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
