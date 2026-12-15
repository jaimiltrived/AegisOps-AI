import React from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  AlertTriangle,
  Cpu,
  FolderKanban,
  HardDrive,
  Server,
} from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { monitoringApi } from "../../api/endpoints";
import { StatCard } from "../StatCard";
import { StatusBadge } from "../StatusBadge";

export const OverviewPanel: React.FC = () => {
  const overviewQuery = useQuery({
    queryKey: ["monitoring-overview"],
    queryFn: monitoringApi.overview,
    refetchInterval: 15000,
  });

  const metricsQuery = useQuery({
    queryKey: ["monitoring-metrics"],
    queryFn: () => monitoringApi.metrics(),
    refetchInterval: 15000,
  });

  const data = overviewQuery.data;
  const snapshots = (metricsQuery.data || [])
    .slice(0, 20)
    .reverse()
    .map((m) => ({
      time: new Date(m.recorded_at).toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
      }),
      value: m.metric_value,
      label: `${m.target_name} (${m.metric_name})`,
      unit: m.unit,
    }));

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">
            Infrastructure Overview
          </h1>
          <p className="text-sm text-slate-400">
            Real-time status from Projects, Applications, Docker Engine, and Prometheus.
          </p>
        </div>
        <StatusBadge label="LIVE MONITORING" variant="live" />
      </div>

      {data && (!data.docker_available || !data.prometheus_available) && (
        <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-xs text-amber-200">
          <p className="font-semibold text-amber-100">
            External Monitoring Collector Status
          </p>
          <ul className="mt-1.5 list-disc space-y-1 pl-4 text-amber-300">
            {!data.docker_available && (
              <li>Docker Engine: Unavailable ({data.docker_error || "Daemon not reachable"})</li>
            )}
            {!data.prometheus_available && (
              <li>Prometheus: Unavailable ({data.prometheus_error || "Endpoint not reachable"})</li>
            )}
          </ul>
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Projects & Apps"
          value={data ? `${data.total_projects} / ${data.total_applications}` : "—"}
          subtitle={
            data
              ? `${data.healthy_applications} healthy, ${data.unhealthy_applications} down`
              : "Loading..."
          }
          icon={FolderKanban}
          statusLabel="LIVE DATA"
          statusVariant="live"
        />
        <StatCard
          title="Cluster CPU"
          value={
            data?.prometheus_available && data.cpu_usage_percent !== null
              ? `${data.cpu_usage_percent}%`
              : "Unavailable"
          }
          subtitle={data?.prometheus_available ? "Prometheus node_cpu" : "Prometheus not connected"}
          icon={Cpu}
          statusLabel={data?.prometheus_available ? "PROMETHEUS" : "UNAVAILABLE"}
          statusVariant={data?.prometheus_available ? "healthy" : "degraded"}
        />
        <StatCard
          title="Cluster Memory"
          value={
            data?.prometheus_available && data.memory_usage_percent !== null
              ? `${data.memory_usage_percent}%`
              : "Unavailable"
          }
          subtitle={data?.prometheus_available ? "Prometheus node_memory" : "Prometheus not connected"}
          icon={HardDrive}
          statusLabel={data?.prometheus_available ? "PROMETHEUS" : "UNAVAILABLE"}
          statusVariant={data?.prometheus_available ? "healthy" : "degraded"}
        />
        <StatCard
          title="Docker & Alerts"
          value={
            data?.docker_available && data.container_count !== null
              ? `${data.container_count} containers`
              : "Unavailable"
          }
          subtitle={`${data?.active_alerts ?? 0} active alerts`}
          icon={data?.active_alerts ? AlertTriangle : Server}
          statusLabel={data?.active_alerts ? `${data.active_alerts} FIRING` : "NOMINAL"}
          statusVariant={data?.active_alerts ? "critical" : "healthy"}
        />
      </div>

      <div className="rounded-xl border border-slate-800 bg-navy-800/80 p-5">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h3 className="text-base font-semibold text-slate-100">
              Recorded Metric Snapshots
            </h3>
            <p className="text-xs text-slate-400">
              Historical measurements persisted from health checks and Prometheus scrapes.
            </p>
          </div>
          <Activity className="h-4 w-4 text-blue-400" />
        </div>

        {snapshots.length === 0 ? (
          <div className="flex h-48 items-center justify-center rounded-lg border border-dashed border-slate-700 text-xs text-slate-400">
            No metric snapshots recorded yet. Register an application with a health-check URL and run a check, or connect Prometheus.
          </div>
        ) : (
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={snapshots} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
                <defs>
                  <linearGradient id="metricGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#3B82F6" stopOpacity={0.35} />
                    <stop offset="95%" stopColor="#3B82F6" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="time" stroke="#64748B" fontSize={11} />
                <YAxis stroke="#64748B" fontSize={11} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0B0F19",
                    borderColor: "#334155",
                    borderRadius: "8px",
                    color: "#F1F5F9",
                    fontSize: "12px",
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="value"
                  name="Measured Value"
                  stroke="#3B82F6"
                  strokeWidth={2}
                  fillOpacity={1}
                  fill="url(#metricGrad)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>
    </div>
  );
};
