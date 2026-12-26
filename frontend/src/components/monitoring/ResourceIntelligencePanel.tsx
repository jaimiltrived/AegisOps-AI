import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Cpu, HardDrive, MemoryStick } from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { analyticsApi } from "../../api/endpoints";
import { StatCard } from "../StatCard";
import { StatusBadge } from "../StatusBadge";

export const ResourceIntelligencePanel: React.FC = () => {
  const [windowHours, setWindowHours] = useState(24);

  const resQuery = useQuery({
    queryKey: ["analytics-resources", windowHours],
    queryFn: () => analyticsApi.resources(windowHours),
  });

  const data = resQuery.data;
  const chartData = (data?.cpu_trends || []).map((pt) => ({
    time: new Date(pt.recorded_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
    cpu: pt.value,
  }));

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Resource Intelligence</h1>
          <p className="text-sm text-slate-400">
            Utilization trends, idle target detection, and sizing recommendations from MetricSnapshots.
          </p>
        </div>
        <select
          aria-label="Resource time window"
          value={windowHours}
          onChange={(e) => setWindowHours(Number(e.target.value))}
          className="rounded-lg border border-slate-700 bg-navy-900 px-3 py-1.5 text-xs text-slate-200"
        >
          <option value={6}>Last 6 hours</option>
          <option value={24}>Last 24 hours</option>
          <option value={168}>Last 7 days</option>
        </select>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard
          title="Avg CPU Utilization"
          value={data?.cpu_avg_percent !== null && data?.cpu_avg_percent !== undefined ? `${data.cpu_avg_percent}%` : "No Telemetry"}
          subtitle={`${data?.total_snapshots ?? 0} snapshots`}
          icon={Cpu}
          statusLabel={data?.cpu_avg_percent !== null && data?.cpu_avg_percent !== undefined ? "RECORDED" : "MISSING"}
          statusVariant={data?.cpu_avg_percent !== null && data?.cpu_avg_percent !== undefined ? "live" : "degraded"}
        />
        <StatCard
          title="Avg Memory Utilization"
          value={data?.memory_avg_percent !== null && data?.memory_avg_percent !== undefined ? `${data.memory_avg_percent}%` : "No Telemetry"}
          subtitle="Recorded RAM average"
          icon={MemoryStick}
          statusLabel={data?.memory_avg_percent !== null && data?.memory_avg_percent !== undefined ? "RECORDED" : "MISSING"}
          statusVariant={data?.memory_avg_percent !== null && data?.memory_avg_percent !== undefined ? "live" : "degraded"}
        />
        <StatCard
          title="Avg Storage Utilization"
          value={data?.storage_avg_percent !== null && data?.storage_avg_percent !== undefined ? `${data.storage_avg_percent}%` : "No Telemetry"}
          subtitle="Recorded disk average"
          icon={HardDrive}
          statusLabel={data?.storage_avg_percent !== null && data?.storage_avg_percent !== undefined ? "RECORDED" : "MISSING"}
          statusVariant={data?.storage_avg_percent !== null && data?.storage_avg_percent !== undefined ? "live" : "degraded"}
        />
      </div>

      {chartData.length > 0 && (
        <div className="rounded-xl border border-slate-800 bg-navy-800/80 p-5">
          <h3 className="mb-3 text-sm font-semibold text-slate-100">CPU Utilization Trend (%)</h3>
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="time" stroke="#64748B" fontSize={11} />
                <YAxis stroke="#64748B" fontSize={11} unit="%" />
                <Tooltip contentStyle={{ backgroundColor: "#0B0F19", borderColor: "#334155" }} />
                <Area type="monotone" dataKey="cpu" stroke="#3B82F6" fill="#3B82F6" fillOpacity={0.2} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      <div className="rounded-xl border border-slate-800 bg-navy-800/80 p-5 space-y-3">
        <h3 className="text-base font-semibold text-slate-100">Target Sizing &amp; Idle Analysis</h3>
        {(data?.targets || []).map((t) => (
          <div
            key={t.target_name}
            className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-800 bg-navy-900/70 p-3.5 text-xs"
          >
            <div>
              <p className="font-semibold text-slate-100">{t.target_name}</p>
              <p className="mt-0.5 text-slate-400">{t.recommendation}</p>
            </div>
            <StatusBadge
              label={t.classification.toUpperCase()}
              variant={t.classification === "idle" || t.classification === "high_utilization" ? "degraded" : "live"}
            />
          </div>
        ))}
        {(!data || data.targets.length === 0) && (
          <p className="text-xs text-slate-400">{data?.notes || "No telemetry available."}</p>
        )}
      </div>
    </div>
  );
};
