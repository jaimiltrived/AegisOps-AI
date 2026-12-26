import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { AlertCircle, Box, RefreshCw } from "lucide-react";
import { k8sApi } from "../../api/endpoints";
import { StatusBadge } from "../StatusBadge";

export const KubernetesPanel: React.FC = () => {
  const [namespace, setNamespace] = useState("default");

  const podsQuery = useQuery({
    queryKey: ["k8s-pods", namespace],
    queryFn: () => k8sApi.pods(namespace),
  });

  const eventsQuery = useQuery({
    queryKey: ["k8s-events", namespace],
    queryFn: () => k8sApi.events(namespace),
  });

  const podsData = podsQuery.data;

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Kubernetes Cluster Monitoring</h1>
          <p className="text-sm text-slate-400">
            Read-only pod readiness, restart counts, and namespace events.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <input
            type="text"
            aria-label="Kubernetes namespace"
            value={namespace}
            onChange={(e) => setNamespace(e.target.value)}
            className="rounded-lg border border-slate-700 bg-navy-900 px-3 py-1.5 text-xs text-slate-100"
            placeholder="namespace"
          />
          <button
            type="button"
            onClick={() => {
              podsQuery.refetch();
              eventsQuery.refetch();
            }}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-navy-800 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-navy-700"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </button>
        </div>
      </div>

      {podsData && !podsData.available && (
        <div className="flex items-start gap-3 rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-xs text-amber-200">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
          <div>
            <p className="font-semibold text-amber-100">Kubernetes Cluster Unavailable</p>
            <p className="mt-1 text-amber-300">{podsData.error}</p>
          </div>
        </div>
      )}

      {podsData?.available && (
        <div className="overflow-hidden rounded-xl border border-slate-800 bg-navy-800/80">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-800 bg-navy-900 text-slate-400">
              <tr>
                <th className="px-4 py-3 font-medium">Pod</th>
                <th className="px-4 py-3 font-medium">Namespace</th>
                <th className="px-4 py-3 font-medium">Phase</th>
                <th className="px-4 py-3 font-medium">Ready</th>
                <th className="px-4 py-3 font-medium">Restarts</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800 text-slate-200">
              {podsData.pods.map((p) => (
                <tr key={p.name}>
                  <td className="px-4 py-3 font-medium flex items-center gap-2">
                    <Box className="h-3.5 w-3.5 text-blue-400" />
                    {p.name}
                  </td>
                  <td className="px-4 py-3 text-slate-400">{p.namespace}</td>
                  <td className="px-4 py-3">{p.phase}</td>
                  <td className="px-4 py-3">
                    <StatusBadge label={p.ready ? "READY" : "NOT READY"} variant={p.ready ? "healthy" : "critical"} />
                  </td>
                  <td className="px-4 py-3">{p.restart_count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
