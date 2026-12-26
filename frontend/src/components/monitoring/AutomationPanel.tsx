import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Clock,
  OctagonAlert,
  PauseCircle,
  Play,
  Plus,
  Power,
  ShieldCheck,
  Trash2,
  Zap,
} from "lucide-react";
import { automationApi } from "../../api/endpoints";
import { StatusBadge } from "../StatusBadge";
import { PageHeader } from "../ui/PageHeader";

const TRIGGER_OPTIONS = [
  { value: "app_health_failed", label: "Application Health Failed" },
  { value: "metric_threshold_breached", label: "Metric Threshold Breached" },
  { value: "incident_created", label: "Incident Created" },
  { value: "deployment_failed", label: "Deployment Failed" },
  { value: "k8s_pod_failed", label: "Kubernetes Pod Failed" },
  { value: "security_finding", label: "Security Finding" },
];

const ACTION_OPTIONS = [
  { value: "collect_evidence", label: "Collect Evidence" },
  { value: "run_ai_rca", label: "Run AI RCA" },
  { value: "notify_owner", label: "Notify Owner" },
  { value: "propose_recovery", label: "Propose Controlled Recovery" },
];

export const AutomationPanel: React.FC = () => {
  const qc = useQueryClient();
  const [execFilter, setExecFilter] = useState<string>("");
  const [ruleName, setRuleName] = useState("");
  const [triggerEvent, setTriggerEvent] = useState("app_health_failed");
  const [selectedActions, setSelectedActions] = useState<string[]>([
    "collect_evidence",
    "run_ai_rca",
    "notify_owner",
  ]);
  const [riskLevel, setRiskLevel] = useState<"low" | "medium" | "high">("medium");
  const [cooldownSeconds, setCooldownSeconds] = useState(300);

  const overviewQuery = useQuery({
    queryKey: ["automation-overview"],
    queryFn: automationApi.overview,
  });
  const rulesQuery = useQuery({
    queryKey: ["automation-rules"],
    queryFn: automationApi.listRules,
  });
  const jobsQuery = useQuery({
    queryKey: ["automation-jobs"],
    queryFn: automationApi.listJobs,
  });
  const executionsQuery = useQuery({
    queryKey: ["automation-executions", execFilter],
    queryFn: () => automationApi.listExecutions(execFilter || undefined),
  });

  const invalidateAll = () => {
    qc.invalidateQueries({ queryKey: ["automation-overview"] });
    qc.invalidateQueries({ queryKey: ["automation-rules"] });
    qc.invalidateQueries({ queryKey: ["automation-jobs"] });
    qc.invalidateQueries({ queryKey: ["automation-executions"] });
  };

  const createRuleMut = useMutation({
    mutationFn: automationApi.createRule,
    onSuccess: () => {
      setRuleName("");
      invalidateAll();
    },
  });

  const toggleRuleMut = useMutation({ mutationFn: automationApi.toggleRule, onSuccess: invalidateAll });
  const pauseRuleMut = useMutation({ mutationFn: automationApi.pauseRule, onSuccess: invalidateAll });
  const testRuleMut = useMutation({
    mutationFn: ({ id, dryRun }: { id: string; dryRun: boolean }) =>
      automationApi.testRule(id, dryRun),
    onSuccess: invalidateAll,
  });
  const deleteRuleMut = useMutation({ mutationFn: automationApi.deleteRule, onSuccess: invalidateAll });

  const runJobMut = useMutation({ mutationFn: automationApi.runJob, onSuccess: invalidateAll });
  const toggleJobMut = useMutation({ mutationFn: automationApi.toggleJob, onSuccess: invalidateAll });

  const emergencyMut = useMutation({
    mutationFn: automationApi.setEmergencyStop,
    onSuccess: invalidateAll,
  });
  const pauseAllMut = useMutation({
    mutationFn: automationApi.setGlobalPause,
    onSuccess: invalidateAll,
  });

  const ov = overviewQuery.data;
  const control = ov?.control;

  const toggleActionChoice = (val: string) => {
    setSelectedActions((prev) =>
      prev.includes(val) ? prev.filter((x) => x !== val) : [...prev, val]
    );
  };

  const handleCreateRule = (e: React.FormEvent) => {
    e.preventDefault();
    if (!ruleName.trim() || selectedActions.length === 0) return;
    createRuleMut.mutate({
      name: ruleName.trim(),
      trigger_event: triggerEvent,
      actions: selectedActions,
      risk_level: riskLevel,
      approval_policy: "require_approval",
      cooldown_seconds: Number(cooldownSeconds) || 300,
    });
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Automation Center"
        description="Event-driven operations, scheduled jobs, approval policies, and execution transparency."
        badge={
          control?.emergency_stop ? (
            <StatusBadge label="EMERGENCY STOP ACTIVE" variant="critical" />
          ) : control?.global_paused ? (
            <StatusBadge label="AUTOMATION PAUSED" variant="degraded" />
          ) : (
            <StatusBadge label="AUTOMATION ACTIVE" variant="healthy" />
          )
        }
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => pauseAllMut.mutate(!(control?.global_paused ?? false))}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-navy-800 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-navy-700"
            >
              <PauseCircle className="h-3.5 w-3.5" />
              {control?.global_paused ? "Resume All" : "Pause All"}
            </button>
            <button
              type="button"
              onClick={() => emergencyMut.mutate(!(control?.emergency_stop ?? false))}
              className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-semibold ${
                control?.emergency_stop
                  ? "border-emerald-500/40 bg-emerald-500/15 text-emerald-300"
                  : "border-rose-500/40 bg-rose-500/15 text-rose-300"
              }`}
            >
              <OctagonAlert className="h-3.5 w-3.5" />
              {control?.emergency_stop ? "Clear Emergency Stop" : "Emergency Stop"}
            </button>
          </div>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border border-slate-800 bg-navy-900 p-4">
          <p className="text-xs font-medium text-slate-400">Active Rules</p>
          <p className="mt-1 text-2xl font-bold text-slate-100">
            {ov ? `${ov.active_rules} / ${ov.total_rules}` : "—"}
          </p>
          <p className="mt-1 text-[11px] text-slate-500">
            {ov ? `${ov.paused_rules} paused` : "Loading..."}
          </p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-navy-900 p-4">
          <p className="text-xs font-medium text-slate-400">Executions</p>
          <p className="mt-1 text-2xl font-bold text-slate-100">{ov?.total_executions ?? "—"}</p>
          <p className="mt-1 text-[11px] text-slate-500">
            {ov ? `${ov.completed_executions} completed • ${ov.failed_executions} failed` : "Loading..."}
          </p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-navy-900 p-4">
          <p className="text-xs font-medium text-slate-400">Waiting Approval</p>
          <p className="mt-1 text-2xl font-bold text-amber-400">
            {ov?.waiting_approval_executions ?? "—"}
          </p>
          <p className="mt-1 text-[11px] text-slate-500">High-risk actions require human review</p>
        </div>
        <div className="rounded-xl border border-slate-800 bg-navy-900 p-4">
          <p className="text-xs font-medium text-slate-400">Scheduled Jobs</p>
          <p className="mt-1 text-2xl font-bold text-slate-100">
            {ov ? `${ov.enabled_jobs_count} / ${ov.scheduled_jobs_count}` : "—"}
          </p>
          <p className="mt-1 text-[11px] text-slate-500">Persistent DB-locked intervals</p>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="space-y-4 rounded-xl border border-slate-800 bg-navy-900 p-5 lg:col-span-5">
          <div className="flex items-center gap-2">
            <Plus className="h-4 w-4 text-blue-400" />
            <h3 className="text-sm font-semibold text-slate-100">Rule Builder</h3>
          </div>
          <form onSubmit={handleCreateRule} className="space-y-3">
            <input
              type="text"
              placeholder="Rule name (e.g., API Health Recovery)"
              value={ruleName}
              onChange={(e) => setRuleName(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100 placeholder-slate-500 focus:border-blue-500 focus:outline-none"
            />
            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-[11px] text-slate-400">Trigger Event</label>
                <select
                  aria-label="Trigger Event"
                  value={triggerEvent}
                  onChange={(e) => setTriggerEvent(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100"
                >
                  {TRIGGER_OPTIONS.map((t) => (
                    <option key={t.value} value={t.value}>
                      {t.label}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block text-[11px] text-slate-400">Risk Level</label>
                <select
                  aria-label="Risk Level"
                  value={riskLevel}
                  onChange={(e) => setRiskLevel(e.target.value as "low" | "medium" | "high")}
                  className="w-full rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100"
                >
                  <option value="low">Low</option>
                  <option value="medium">Medium</option>
                  <option value="high">High</option>
                </select>
              </div>
            </div>

            <div>
              <label className="mb-1.5 block text-[11px] text-slate-400">
                Allowlisted Pipeline Actions
              </label>
              <div className="grid gap-1.5 sm:grid-cols-2">
                {ACTION_OPTIONS.map((act) => (
                  <label
                    key={act.value}
                    className="flex items-center gap-2 rounded-lg border border-slate-800 bg-navy-950 px-2.5 py-1.5 text-xs text-slate-300"
                  >
                    <input
                      type="checkbox"
                      checked={selectedActions.includes(act.value)}
                      onChange={() => toggleActionChoice(act.value)}
                    />
                    {act.label}
                  </label>
                ))}
              </div>
            </div>

            <div className="flex items-center justify-between gap-3">
              <div className="flex items-center gap-2">
                <label className="text-[11px] text-slate-400">Cooldown (s)</label>
                <input
                  type="number"
                  min={0}
                  max={86400}
                  value={cooldownSeconds}
                  onChange={(e) => setCooldownSeconds(Number(e.target.value))}
                  className="w-24 rounded-lg border border-slate-700 bg-navy-950 px-2.5 py-1.5 text-xs text-slate-100"
                />
              </div>
              <button
                type="submit"
                disabled={createRuleMut.isPending}
                className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-500 disabled:opacity-50"
              >
                <Zap className="h-3.5 w-3.5" />
                Create Rule
              </button>
            </div>
          </form>
        </div>

        <div className="space-y-3 rounded-xl border border-slate-800 bg-navy-900 p-5 lg:col-span-7">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-100">Automation Rules</h3>
            <span className="text-xs text-slate-400">{rulesQuery.data?.length ?? 0} configured</span>
          </div>
          <div className="space-y-2.5">
            {(rulesQuery.data || []).map((rule) => {
              const actions: string[] = JSON.parse(rule.actions_json || "[]");
              return (
                <div
                  key={rule.id}
                  className="rounded-lg border border-slate-800 bg-navy-950/80 p-3.5"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-sm font-semibold text-slate-100">{rule.name}</span>
                        <StatusBadge
                          label={
                            !rule.enabled
                              ? "DISABLED"
                              : rule.paused
                              ? "PAUSED"
                              : "ENABLED"
                          }
                          variant={!rule.enabled ? "degraded" : rule.paused ? "degraded" : "healthy"}
                        />
                        <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] text-slate-300">
                          {rule.trigger_event}
                        </span>
                      </div>
                      <p className="mt-1 text-xs text-slate-400">
                        Actions: {actions.join(" → ")} • Policy: {rule.approval_policy} • Cooldown:{" "}
                        {rule.cooldown_seconds}s
                      </p>
                    </div>

                    <div className="flex flex-wrap items-center gap-1.5">
                      <button
                        type="button"
                        onClick={() => testRuleMut.mutate({ id: rule.id, dryRun: true })}
                        className="rounded-lg border border-slate-700 bg-navy-800 px-2.5 py-1 text-[11px] font-medium text-slate-200 hover:bg-navy-700"
                      >
                        Dry Run
                      </button>
                      <button
                        type="button"
                        onClick={() => pauseRuleMut.mutate(rule.id)}
                        className="rounded-lg border border-slate-700 bg-navy-800 px-2.5 py-1 text-[11px] font-medium text-slate-200 hover:bg-navy-700"
                      >
                        {rule.paused ? "Resume" : "Pause"}
                      </button>
                      <button
                        type="button"
                        onClick={() => toggleRuleMut.mutate(rule.id)}
                        className="rounded-lg border border-blue-500/30 bg-blue-600/15 px-2.5 py-1 text-[11px] font-medium text-blue-300 hover:bg-blue-600/25"
                      >
                        <Power className="mr-1 inline h-3 w-3" />
                        {rule.enabled ? "Disable" : "Enable"}
                      </button>
                      <button
                        type="button"
                        aria-label={`Delete ${rule.name}`}
                        onClick={() => deleteRuleMut.mutate(rule.id)}
                        className="rounded-lg border border-slate-700 p-1 text-slate-400 hover:text-rose-400"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="space-y-3 rounded-xl border border-slate-800 bg-navy-900 p-5 lg:col-span-5">
          <div className="flex items-center gap-2">
            <Clock className="h-4 w-4 text-blue-400" />
            <h3 className="text-sm font-semibold text-slate-100">Scheduled Jobs</h3>
          </div>
          <div className="space-y-2.5">
            {(jobsQuery.data || []).map((job) => (
              <div
                key={job.id}
                className="flex items-center justify-between gap-3 rounded-lg border border-slate-800 bg-navy-950/80 p-3"
              >
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="truncate text-xs font-semibold text-slate-100">{job.name}</span>
                    <StatusBadge
                      label={job.enabled ? (job.last_status || "READY").toUpperCase() : "DISABLED"}
                      variant={
                        !job.enabled
                          ? "degraded"
                          : job.last_status === "failed"
                          ? "critical"
                          : "healthy"
                      }
                    />
                  </div>
                  <p className="mt-0.5 text-[11px] text-slate-400">
                    Every {job.interval_seconds}s •{" "}
                    {job.last_run_at
                      ? `Last: ${new Date(job.last_run_at).toLocaleTimeString()}`
                      : "Not run yet"}
                  </p>
                </div>
                <div className="flex shrink-0 items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => runJobMut.mutate(job.id)}
                    className="inline-flex items-center gap-1 rounded-lg border border-blue-500/30 bg-blue-600/15 px-2.5 py-1 text-[11px] font-medium text-blue-300 hover:bg-blue-600/25"
                  >
                    <Play className="h-3 w-3" />
                    Run
                  </button>
                  <button
                    type="button"
                    onClick={() => toggleJobMut.mutate(job.id)}
                    className="rounded-lg border border-slate-700 bg-navy-800 px-2 py-1 text-[11px] text-slate-300 hover:bg-navy-700"
                  >
                    {job.enabled ? "Disable" : "Enable"}
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="space-y-3 rounded-xl border border-slate-800 bg-navy-900 p-5 lg:col-span-7">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-blue-400" />
              <h3 className="text-sm font-semibold text-slate-100">
                Execution History & Transparency
              </h3>
            </div>
            <select
              aria-label="Filter executions by status"
              value={execFilter}
              onChange={(e) => setExecFilter(e.target.value)}
              className="rounded-lg border border-slate-700 bg-navy-950 px-2.5 py-1 text-xs text-slate-200"
            >
              <option value="">All Statuses</option>
              <option value="completed">Completed</option>
              <option value="waiting_approval">Waiting Approval</option>
              <option value="failed">Failed</option>
              <option value="skipped">Skipped</option>
            </select>
          </div>

          <div className="space-y-2.5">
            {(executionsQuery.data || []).map((ex) => {
              const steps: { step: string; status: string; detail: string }[] = JSON.parse(
                ex.steps_json || "[]"
              );
              return (
                <div
                  key={ex.id}
                  className="rounded-lg border border-slate-800 bg-navy-950/80 p-3.5"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <StatusBadge
                        label={ex.status.toUpperCase()}
                        variant={
                          ex.status === "completed"
                            ? "healthy"
                            : ex.status === "failed"
                            ? "critical"
                            : "degraded"
                        }
                      />
                      {ex.dry_run && (
                        <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] font-medium text-slate-300">
                          DRY RUN
                        </span>
                      )}
                      <span className="text-xs font-medium text-slate-200">
                        {ex.trigger_reason}
                      </span>
                    </div>
                    <span className="text-[11px] text-slate-500">
                      {new Date(ex.started_at).toLocaleString()}
                    </span>
                  </div>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {steps.map((s, idx) => (
                      <span
                        key={`${ex.id}-${idx}`}
                        title={s.detail}
                        className="rounded border border-slate-800 bg-navy-900 px-2 py-0.5 text-[11px] text-slate-300"
                      >
                        {s.step}: {s.status}
                      </span>
                    ))}
                  </div>
                  {ex.error_message && (
                    <p className="mt-1.5 text-xs text-rose-400">{ex.error_message}</p>
                  )}
                </div>
              );
            })}
            {executionsQuery.data?.length === 0 && (
              <p className="text-xs text-slate-500">
                No automation executions recorded yet. Use &quot;Dry Run&quot; on any rule to test.
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
