import React from "react";
import { useQuery } from "@tanstack/react-query";
import { AlertCircle, Container, RefreshCw } from "lucide-react";
import { monitoringApi } from "../../api/endpoints";
import { StatusBadge } from "../StatusBadge";

export const ContainersPanel: React.FC = () => {
  const containersQuery = useQuery({
    queryKey: ["monitoring-containers"],
    queryFn: monitoringApi.containers,
    refetchInterval: 15000,
  });

  const data = containersQuery.data;

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Docker Container Monitoring</h1>
          <p className="text-sm text-slate-400">
            Read-only container discovery, health status, CPU, memory, and restart counts.
          </p>
        </div>
        <button
          type="button"
          onClick={() => containersQuery.refetch()}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-navy-800 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-navy-700"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${containersQuery.isFetching ? "animate-spin" : ""}`} />
          Poll Containers
        </button>
      </div>

      {data && !data.available && (
        <div className="flex items-start gap-3 rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-sm text-amber-200">
          <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-amber-400" />
          <div>
            <p className="font-semibold text-amber-100">Docker Daemon Unavailable</p>
            <p className="mt-1 text-xs text-amber-300">
              {data.error || "Unable to connect to the local Docker Engine."}
            </p>
          </div>
        </div>
      )}

      {data?.available && (
        <div className="overflow-hidden rounded-xl border border-slate-800 bg-navy-800/80">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-800 bg-navy-900 text-slate-400">
              <tr>
                <th className="px-4 py-3 font-medium">Container</th>
                <th className="px-4 py-3 font-medium">Image</th>
                <th className="px-4 py-3 font-medium">Status</th>
                <th className="px-4 py-3 font-medium">CPU</th>
                <th className="px-4 py-3 font-medium">Memory</th>
                <th className="px-4 py-3 font-medium">Restarts</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800 text-slate-200">
              {data.containers.map((c) => (
                <tr key={c.container_id} className="hover:bg-navy-900/50">
                  <td className="px-4 py-3 font-medium">
                    <div className="flex items-center gap-2">
                      <Container className="h-4 w-4 text-blue-400" />
                      <div>
                        <p>{c.name}</p>
                        <p className="font-mono text-[10px] text-slate-500">{c.container_id}</p>
                      </div>
                    </div>
                  </td>
                  <td className="px-4 py-3 text-slate-400">{c.image}</td>
                  <td className="px-4 py-3">
                    <StatusBadge
                      label={`${c.status} (${c.health})`}
                      variant={c.status === "running" ? "healthy" : "critical"}
                    />
                  </td>
                  <td className="px-4 py-3">
                    {c.cpu_percent !== null ? `${c.cpu_percent}%` : "N/A"}
                  </td>
                  <td className="px-4 py-3">
                    {c.memory_usage_mb !== null && c.memory_percent !== null
                      ? `${c.memory_usage_mb} MB (${c.memory_percent}%)`
                      : "N/A"}
                  </td>
                  <td className="px-4 py-3">{c.restart_count}</td>
                </tr>
              ))}
              {data.containers.length === 0 && (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-slate-400">
                    Docker daemon is connected, but no containers were found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
