import React from "react";
import { useQuery } from "@tanstack/react-query";
import { Activity, CheckCircle2, Clock, ShieldAlert } from "lucide-react";
import { reportsApi } from "../../api/endpoints";
import { StatCard } from "../StatCard";

export const ReliabilityPanel: React.FC = () => {
  const overviewQuery = useQuery({
    queryKey: ["reports-overview"],
    queryFn: reportsApi.overview,
  });

  const ov = overviewQuery.data;
  const rel = ov?.reliability;

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-100">Reliability &amp; SRE Reports</h1>
        <p className="text-sm text-slate-400">
          MTTD, MTTR, Deployment Success Rate, and Recovery Effectiveness computed strictly from recorded events.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="MTTD"
          value={rel?.mttd_seconds !== null && rel?.mttd_seconds !== undefined ? `${rel.mttd_seconds}s` : "No Data"}
          subtitle="Mean Time to Detect"
          icon={Clock}
        />
        <StatCard
          title="MTTR"
          value={rel?.mttr_seconds !== null && rel?.mttr_seconds !== undefined ? `${rel.mttr_seconds}s` : "No Data"}
          subtitle={`${rel?.resolved_incidents ?? 0} resolved incidents`}
          icon={Activity}
        />
        <StatCard
          title="Deployment Success"
          value={rel?.deployment_success_rate_percent !== null && rel?.deployment_success_rate_percent !== undefined ? `${rel.deployment_success_rate_percent}%` : "No Data"}
          subtitle={`${rel?.successful_deployments ?? 0} / ${rel?.total_deployments ?? 0} deployments`}
          icon={CheckCircle2}
        />
        <StatCard
          title="Recovery Effectiveness"
          value={rel?.recovery_effectiveness_percent !== null && rel?.recovery_effectiveness_percent !== undefined ? `${rel.recovery_effectiveness_percent}%` : "No Data"}
          subtitle={`${rel?.successful_recovery_executions ?? 0} / ${rel?.total_recovery_executions ?? 0} executions`}
          icon={ShieldAlert}
        />
      </div>

      {rel && (
        <div className="rounded-xl border border-slate-800 bg-navy-800/80 p-5 space-y-3">
          <h3 className="text-base font-semibold text-slate-100">Metric Calculation Methodology</h3>
          <div className="space-y-2">
            {rel.formulas.map((f) => (
              <div key={f.metric} className="rounded-lg border border-slate-800 bg-navy-900/70 p-3 text-xs">
                <p className="font-semibold text-slate-100">{f.metric}</p>
                <p className="mt-0.5 font-mono text-blue-300">{f.formula}</p>
                <p className="mt-0.5 text-slate-400">{f.missing_data_rule}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
