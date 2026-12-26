import React from "react";
import { useQuery } from "@tanstack/react-query";
import { DollarSign, Info } from "lucide-react";
import { analyticsApi } from "../../api/endpoints";
import { StatCard } from "../StatCard";
import { StatusBadge } from "../StatusBadge";

export const AnalyticsPanel: React.FC = () => {
  const costsQuery = useQuery({
    queryKey: ["analytics-costs"],
    queryFn: () => analyticsApi.costs(24),
  });

  const data = costsQuery.data;

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Cost &amp; Capacity Estimates</h1>
          <p className="text-sm text-slate-400">
            Local monthly cost projections derived from configurable rate assumptions.
          </p>
        </div>
        <StatusBadge label="ESTIMATED LOCAL COST" variant="demo" />
      </div>

      {data && (
        <div className="flex items-start gap-3 rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-xs text-amber-200">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
          <p>{data.disclaimer}</p>
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Est. Monthly Total"
          value={data?.estimated_total_monthly_usd !== null && data?.estimated_total_monthly_usd !== undefined ? `$${data.estimated_total_monthly_usd}` : "Unavailable"}
          subtitle="Local projection"
          icon={DollarSign}
          statusLabel="ESTIMATE"
          statusVariant="demo"
        />
        <StatCard
          title="Est. CPU Cost"
          value={data?.estimated_cpu_monthly_usd !== null && data?.estimated_cpu_monthly_usd !== undefined ? `$${data.estimated_cpu_monthly_usd}` : "Unavailable"}
          subtitle="Utilization-weighted"
          icon={DollarSign}
        />
        <StatCard
          title="Est. Memory Cost"
          value={data?.estimated_memory_monthly_usd !== null && data?.estimated_memory_monthly_usd !== undefined ? `$${data.estimated_memory_monthly_usd}` : "Unavailable"}
          subtitle="Utilization-weighted"
          icon={DollarSign}
        />
        <StatCard
          title="Potential Savings"
          value={data?.potential_monthly_savings_usd !== null && data?.potential_monthly_savings_usd !== undefined ? `$${data.potential_monthly_savings_usd}` : "N/A"}
          subtitle="From idle/over-provisioned targets"
          icon={DollarSign}
        />
      </div>

      <div className="rounded-xl border border-slate-800 bg-navy-800/80 p-5 space-y-2">
        <h3 className="text-base font-semibold text-slate-100">Optimization Recommendations</h3>
        {(data?.recommendations || []).map((rec, i) => (
          <div key={i} className="rounded-lg border border-slate-800 bg-navy-900/70 p-3 text-xs text-slate-300">
            {rec}
          </div>
        ))}
      </div>
    </div>
  );
};
