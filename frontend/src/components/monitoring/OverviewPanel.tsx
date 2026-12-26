import React from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  ArrowRight,
  CheckCircle2,
  Cpu,
  FolderKanban,
  HardDrive,
  Rocket,
  ShieldAlert,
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
import { deploymentsApi, incidentsApi, monitoringApi } from "../../api/endpoints";
import type { DashboardTab } from "../Sidebar";
import { StatCard } from "../StatCard";
import { StatusBadge } from "../StatusBadge";
import { PageHeader } from "../ui/PageHeader";
import { EmptyState } from "../ui/EmptyState";
import { SkeletonCard } from "../ui/SkeletonCard";

interface OverviewPanelProps {
  onNavigate?: (tab: DashboardTab) => void;
}

export const OverviewPanel: React.FC<OverviewPanelProps> = ({ onNavigate }) => {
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

  const incidentsQuery = useQuery({
    queryKey: ["incidents"],
    queryFn: () => incidentsApi.list(),
    refetchInterval: 15000,
  });

  const deploymentsQuery = useQuery({
    queryKey: ["deployments"],
    queryFn: deploymentsApi.list,
    refetchInterval: 30000,
  });

  const data = overviewQuery.data;
  const openIncidents = (incidentsQuery.data || []).filter(
    (i) => i.status !== "Resolved" && i.status !== "Closed"
  );
  const criticalCount = openIncidents.filter((i) => i.severity === "Critical").length;
  const topIncident = openIncidents[0];

  const snapshots = (metricsQuery.data || [])
    .slice(0, 20)
    .reverse()
    .map((m) => ({
      time: new Date(m.recorded_at).toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit",
      }),
      value: m.metric_value,
      target: m.target_name,
      metric: m.metric_name,
    }));

  const overallHealthy =
    data && data.unhealthy_applications === 0 && openIncidents.length === 0;

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <PageHeader
        title="Infrastructure Overview"
        description="Answer four questions in five seconds: Is everything healthy? Are there active incidents? Are thresholds near limits? What should I do next?"
        badge={
          <StatusBadge
            label={
              !data
                ? "CHECKING"
                : overallHealthy
                ? "ALL SYSTEMS HEALTHY"
                : `${openIncidents.length} ACTIVE INCIDENT${openIncidents.length === 1 ? "" : "S"}`
            }
            variant={!data ? "live" : overallHealthy ? "healthy" : "critical"}
          />
        }
      />

      {topIncident && (
        <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-rose-500/40 bg-rose-500/10 p-4">
          <div className="flex items-start gap-3">
            <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-rose-400" />
            <div>
              <div className="flex items-center gap-2">
                <span className="text-xs font-semibold uppercase tracking-wider text-rose-300">
                  Attention Required
                </span>
                <StatusBadge label={topIncident.severity} variant="critical" />
              </div>
              <p className="mt-1 text-sm font-semibold text-slate-100">{topIncident.title}</p>
              <p className="text-xs text-slate-300">
                Status: {topIncident.status} • Source: {topIncident.detection_source}
              </p>
            </div>
          </div>
          {onNavigate && (
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => onNavigate("ai")}
                className="inline-flex items-center gap-1.5 rounded-lg bg-rose-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-rose-500"
              >
                View AI Investigation
                <ArrowRight className="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                onClick={() => onNavigate("recovery")}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-navy-900 px-3.5 py-2 text-xs font-semibold text-slate-200 hover:bg-navy-800"
              >
                Open Recovery
              </button>
            </div>
          )}
        </div>
      )}

      {overviewQuery.isLoading ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <SkeletonCard />
          <SkeletonCard />
          <SkeletonCard />
          <SkeletonCard />
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard
            title="Applications"
            value={data ? `${data.total_applications}` : "—"}
            subtitle={
              data
                ? `Healthy: ${data.healthy_applications} • Down: ${data.unhealthy_applications}`
                : "Loading..."
            }
            icon={FolderKanban}
            statusLabel={`${data?.total_projects ?? 0} PROJECTS`}
            statusVariant="live"
          />
          <StatCard
            title="Active Incidents"
            value={openIncidents.length}
            subtitle={`${criticalCount} critical • ${data?.active_alerts ?? 0} firing alerts`}
            icon={openIncidents.length > 0 ? ShieldAlert : CheckCircle2}
            statusLabel={openIncidents.length > 0 ? "ACTION NEEDED" : "CLEAR"}
            statusVariant={openIncidents.length > 0 ? "critical" : "healthy"}
          />
          <StatCard
            title="Cluster CPU"
            value={
              data?.prometheus_available && data.cpu_usage_percent !== null
                ? `${data.cpu_usage_percent}%`
                : "Unavailable"
            }
            subtitle={data?.prometheus_available ? "Prometheus live scrape" : "Prometheus not connected"}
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
            subtitle={
              data?.docker_available && data.container_count !== null
                ? `${data.container_count} Docker containers`
                : "Docker not connected"
            }
            icon={HardDrive}
            statusLabel={data?.prometheus_available ? "PROMETHEUS" : "UNAVAILABLE"}
            statusVariant={data?.prometheus_available ? "healthy" : "degraded"}
          />
        </div>
      )}

      {data && (!data.docker_available || !data.prometheus_available) && (
        <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-xs text-amber-200">
          <p className="font-semibold text-amber-100">Collector Status Notice</p>
          <ul className="mt-1 list-disc space-y-1 pl-4 text-amber-300">
            {!data.docker_available && (
              <li>Docker Engine: Unavailable ({data.docker_error || "Daemon not reachable"})</li>
            )}
            {!data.prometheus_available && (
              <li>Prometheus: Unavailable ({data.prometheus_error || "Endpoint not reachable"})</li>
            )}
          </ul>
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="rounded-xl border border-slate-800 bg-navy-800/80 p-5 lg:col-span-2">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h3 className="text-base font-semibold text-slate-100">
                Recorded Telemetry Trend
              </h3>
              <p className="text-xs text-slate-400">
                Real measurements persisted from application health checks and Prometheus.
              </p>
            </div>
            <Activity className="h-4 w-4 text-cyan-400" />
          </div>

          {snapshots.length === 0 ? (
            <EmptyState
              icon={Activity}
              title="No telemetry recorded yet"
              description="Register an application with a health-check URL in Applications and click 'Check Now' to start collecting live response times."
              action={
                onNavigate && (
                  <button
                    type="button"
                    onClick={() => onNavigate("applications")}
                    className="rounded-lg bg-cyan-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-cyan-500"
                  >
                    Go to Applications
                  </button>
                )
              }
            />
          ) : (
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={snapshots} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
                  <defs>
                    <linearGradient id="metricGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#06B6D4" stopOpacity={0.35} />
                      <stop offset="95%" stopColor="#06B6D4" stopOpacity={0} />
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
                    stroke="#06B6D4"
                    strokeWidth={2}
                    fillOpacity={1}
                    fill="url(#metricGrad)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-800 bg-navy-800/80 p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-semibold text-slate-100">Recent Deployments</h3>
            <Rocket className="h-4 w-4 text-cyan-400" />
          </div>
          {(deploymentsQuery.data || []).slice(0, 4).map((dep) => (
            <div
              key={dep.id}
              className="rounded-lg border border-slate-800 bg-navy-900/70 p-3 text-xs"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="truncate font-semibold text-slate-100">{dep.repository}</span>
                <StatusBadge
                  label={dep.health_verified ? "VERIFIED" : dep.deployment_status.toUpperCase()}
                  variant={dep.deployment_status === "failed" ? "critical" : dep.health_verified ? "healthy" : "degraded"}
                />
              </div>
              <p className="mt-1 text-slate-400">
                {dep.environment} • <span className="font-mono">{dep.commit_sha.slice(0, 7)}</span>
              </p>
            </div>
          ))}
          {(!deploymentsQuery.data || deploymentsQuery.data.length === 0) && (
            <p className="text-xs text-slate-500">No deployments recorded yet.</p>
          )}
        </div>
      </div>
    </div>
  );
};
