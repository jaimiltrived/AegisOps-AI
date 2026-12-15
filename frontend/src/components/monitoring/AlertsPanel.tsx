import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BellRing, Plus } from "lucide-react";
import { monitoringApi } from "../../api/endpoints";
import { StatusBadge } from "../StatusBadge";

export const AlertsPanel: React.FC = () => {
  const qc = useQueryClient();
  const [name, setName] = useState("");
  const [metricType, setMetricType] = useState("cpu_percent");
  const [operator, setOperator] = useState("gt");
  const [threshold, setThreshold] = useState("90");
  const [severity, setSeverity] = useState("High");

  const rulesQuery = useQuery({
    queryKey: ["monitoring-rules"],
    queryFn: monitoringApi.rules,
  });

  const alertsQuery = useQuery({
    queryKey: ["monitoring-alerts"],
    queryFn: monitoringApi.alerts,
    refetchInterval: 15000,
  });

  const createRuleMut = useMutation({
    mutationFn: monitoringApi.createRule,
    onSuccess: () => {
      setName("");
      qc.invalidateQueries({ queryKey: ["monitoring-rules"] });
    },
  });

  const handleCreateRule = (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    createRuleMut.mutate({
      name: name.trim(),
      metric_type: metricType,
      operator,
      threshold: Number(threshold),
      severity,
    });
  };

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-100">Alerts &amp; Threshold Rules</h1>
        <p className="text-sm text-slate-400">
          Configure threshold rules and inspect triggered alerts with supporting evidence.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="space-y-4 rounded-xl border border-slate-800 bg-navy-800/80 p-5">
          <h2 className="flex items-center gap-2 text-base font-semibold text-slate-100">
            <BellRing className="h-4 w-4 text-rose-400" />
            Alert History
          </h2>
          <div className="space-y-3">
            {(alertsQuery.data || []).map((alert) => (
              <div
                key={alert.id}
                className="rounded-lg border border-slate-800 bg-navy-900/70 p-3.5"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-medium text-slate-100">{alert.title}</span>
                  <div className="flex items-center gap-2">
                    <StatusBadge
                      label={alert.severity}
                      variant={alert.severity === "Critical" ? "critical" : "degraded"}
                    />
                    <StatusBadge
                      label={alert.status.toUpperCase()}
                      variant={alert.status === "firing" ? "critical" : "healthy"}
                    />
                  </div>
                </div>
                {alert.evidence && (
                  <pre className="mt-2 overflow-x-auto rounded bg-navy-950 p-2 text-[11px] text-slate-400">
                    {alert.evidence}
                  </pre>
                )}
              </div>
            ))}
            {alertsQuery.data?.length === 0 && (
              <p className="text-xs text-slate-500">No alerts have been triggered.</p>
            )}
          </div>
        </div>

        <div className="space-y-4 rounded-xl border border-slate-800 bg-navy-800/80 p-5">
          <h2 className="text-base font-semibold text-slate-100">Configurable Alert Rules</h2>

          <form onSubmit={handleCreateRule} className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            <input
              type="text"
              required
              placeholder="Rule name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100 sm:col-span-2"
            />
            <select
              value={metricType}
              onChange={(e) => setMetricType(e.target.value)}
              className="rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100"
            >
              <option value="cpu_percent">cpu_percent</option>
              <option value="memory_percent">memory_percent</option>
              <option value="app_unavailable">app_unavailable</option>
              <option value="http_error_rate">http_error_rate</option>
              <option value="container_restarts">container_restarts</option>
            </select>
            <div className="flex gap-2">
              <select
                value={operator}
                onChange={(e) => setOperator(e.target.value)}
                className="rounded-lg border border-slate-700 bg-navy-950 px-2 py-2 text-xs text-slate-100"
              >
                <option value="gt">&gt;</option>
                <option value="lt">&lt;</option>
                <option value="eq">=</option>
              </select>
              <input
                type="number"
                step="any"
                required
                value={threshold}
                onChange={(e) => setThreshold(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100"
              />
            </div>
            <select
              value={severity}
              onChange={(e) => setSeverity(e.target.value)}
              className="rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100"
            >
              <option value="Critical">Critical</option>
              <option value="High">High</option>
              <option value="Medium">Medium</option>
              <option value="Low">Low</option>
            </select>
            <button
              type="submit"
              disabled={createRuleMut.isPending}
              className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-blue-600 px-3 py-2 text-xs font-semibold text-white hover:bg-blue-500"
            >
              <Plus className="h-3.5 w-3.5" />
              Add Rule
            </button>
          </form>

          <div className="space-y-2 pt-2">
            {(rulesQuery.data || []).map((rule) => (
              <div
                key={rule.id}
                className="flex items-center justify-between rounded-lg border border-slate-800 bg-navy-900/70 p-3"
              >
                <div>
                  <p className="text-xs font-semibold text-slate-100">{rule.name}</p>
                  <p className="text-[11px] text-slate-400">
                    {rule.metric_type} {rule.operator} {rule.threshold}
                  </p>
                </div>
                <StatusBadge label={rule.severity} variant={rule.severity === "Critical" ? "critical" : "live"} />
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
