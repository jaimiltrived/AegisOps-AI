import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, OctagonAlert, Play, ShieldCheck, Wrench, X } from "lucide-react";
import { incidentsApi, projectsApi, recoveryApi } from "../../api/endpoints";
import { StatusBadge } from "../StatusBadge";
import { ConfirmDialog } from "../ui/ConfirmDialog";

export const RecoveryPanel: React.FC = () => {
  const qc = useQueryClient();
  const [projectId, setProjectId] = useState("");
  const [incidentId, setIncidentId] = useState("");
  const [actionType, setActionType] = useState("restart_docker_container");
  const [targetResource, setTargetResource] = useState("");
  const [dryRun, setDryRun] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [confirmExecId, setConfirmExecId] = useState<string | null>(null);

  const projectsQuery = useQuery({ queryKey: ["projects"], queryFn: projectsApi.list });
  const incidentsQuery = useQuery({ queryKey: ["incidents"], queryFn: () => incidentsApi.list() });
  const actionsQuery = useQuery({ queryKey: ["recovery-actions"], queryFn: recoveryApi.actions });
  const requestsQuery = useQuery({ queryKey: ["recovery-requests"], queryFn: recoveryApi.requests });

  const activeProjId = projectId || projectsQuery.data?.[0]?.id || "";

  const createMut = useMutation({
    mutationFn: recoveryApi.createRequest,
    onSuccess: () => {
      setTargetResource("");
      setErrorMsg(null);
      qc.invalidateQueries({ queryKey: ["recovery-requests"] });
    },
    onError: (err: any) => {
      setErrorMsg(err?.response?.data?.detail || "Failed to create recovery request");
    },
  });

  const approveMut = useMutation({
    mutationFn: recoveryApi.approve,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["recovery-requests"] }),
    onError: (err: any) => setErrorMsg(err?.response?.data?.detail || "Approval failed"),
  });

  const rejectMut = useMutation({
    mutationFn: recoveryApi.reject,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["recovery-requests"] }),
  });

  const executeMut = useMutation({
    mutationFn: recoveryApi.execute,
    onSuccess: () => {
      setErrorMsg(null);
      qc.invalidateQueries({ queryKey: ["recovery-requests"] });
      qc.invalidateQueries({ queryKey: ["incidents"] });
    },
    onError: (err: any) => setErrorMsg(err?.response?.data?.detail || "Execution failed"),
  });

  const emergencyMut = useMutation({
    mutationFn: recoveryApi.toggleEmergencyStop,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["recovery-actions"] }),
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeProjId || !targetResource.trim()) return;
    createMut.mutate({
      project_id: activeProjId,
      incident_id: incidentId || undefined,
      action_type: actionType,
      target_resource: targetResource.trim(),
      dry_run: dryRun,
    });
  };

  const emergencyDisabled = actionsQuery.data?.emergency_disabled ?? false;

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Controlled Self-Healing Engine</h1>
          <p className="text-sm text-slate-400">
            Policy-validated, allowlisted recovery operations with human approval and audit trails.
          </p>
        </div>

        <button
          type="button"
          onClick={() => emergencyMut.mutate(!emergencyDisabled)}
          className={`inline-flex items-center gap-2 rounded-lg border px-3.5 py-2 text-xs font-semibold transition-colors ${
            emergencyDisabled
              ? "border-rose-500/40 bg-rose-500/20 text-rose-200"
              : "border-slate-700 bg-navy-800 text-slate-200 hover:border-rose-500/40"
          }`}
        >
          <OctagonAlert className="h-4 w-4 text-rose-400" />
          {emergencyDisabled ? "Emergency Kill Switch: ACTIVE" : "Enable Emergency Kill Switch"}
        </button>
      </div>

      {errorMsg && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-300">
          {errorMsg}
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="space-y-4 rounded-xl border border-slate-800 bg-navy-800/80 p-5">
          <h2 className="flex items-center gap-2 text-base font-semibold text-slate-100">
            <Wrench className="h-4 w-4 text-blue-400" />
            Request Recovery Action
          </h2>

          <form onSubmit={handleSubmit} className="space-y-3">
            <select
              value={activeProjId}
              onChange={(e) => setProjectId(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100"
            >
              {(projectsQuery.data || []).map((p) => (
                <option key={p.id} value={p.id}>{p.name}</option>
              ))}
              {!projectsQuery.data?.length && <option value="">Create a project first</option>}
            </select>

            <select
              value={incidentId}
              onChange={(e) => setIncidentId(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100"
            >
              <option value="">Optional: Link incident</option>
              {(incidentsQuery.data || []).map((inc) => (
                <option key={inc.id} value={inc.id}>{inc.title}</option>
              ))}
            </select>

            <select
              value={actionType}
              onChange={(e) => setActionType(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100"
            >
              {(actionsQuery.data?.actions || []).map((a) => (
                <option key={a.action_type} value={a.action_type}>
                  {a.title} ({a.impact_level})
                </option>
              ))}
            </select>

            <input
              type="text"
              required
              placeholder="Target resource (e.g. payment-api)"
              value={targetResource}
              onChange={(e) => setTargetResource(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100"
            />

            <label className="flex items-center gap-2 text-xs text-slate-300">
              <input
                type="checkbox"
                checked={dryRun}
                onChange={(e) => setDryRun(e.target.checked)}
                className="rounded border-slate-700 bg-navy-950"
              />
              Dry-Run Mode (validate policy without mutating infrastructure)
            </label>

            <button
              type="submit"
              disabled={!activeProjId || createMut.isPending}
              className="w-full rounded-lg bg-blue-600 px-3 py-2 text-xs font-semibold text-white hover:bg-blue-500 disabled:opacity-50"
            >
              Submit Recovery Request
            </button>
          </form>
        </div>

        <div className="space-y-3 rounded-xl border border-slate-800 bg-navy-800/80 p-5 lg:col-span-2">
          <h2 className="flex items-center gap-2 text-base font-semibold text-slate-100">
            <ShieldCheck className="h-4 w-4 text-emerald-400" />
            Recovery Requests &amp; Execution Audit
          </h2>

          {(requestsQuery.data || []).map((req) => (
            <div
              key={req.id}
              className="rounded-lg border border-slate-800 bg-navy-900/70 p-4 space-y-2"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="text-sm font-semibold text-slate-100">
                    {req.action_type} → <span className="font-mono text-blue-300">{req.target_resource}</span>
                  </span>
                  <p className="text-xs text-slate-400">
                    {req.dry_run ? "Dry-Run • " : ""}
                    Approval: {req.approval_status} • Execution: {req.execution_status}
                  </p>
                </div>

                <div className="flex items-center gap-2">
                  {req.approval_status === "pending_approval" && (
                    <>
                      <button
                        type="button"
                        onClick={() => approveMut.mutate(req.id)}
                        className="inline-flex items-center gap-1 rounded border border-emerald-500/30 bg-emerald-500/15 px-2.5 py-1 text-xs font-medium text-emerald-300 hover:bg-emerald-500/25"
                      >
                        <Check className="h-3.5 w-3.5" />
                        Approve
                      </button>
                      <button
                        type="button"
                        onClick={() => rejectMut.mutate(req.id)}
                        className="inline-flex items-center gap-1 rounded border border-rose-500/30 bg-rose-500/15 px-2.5 py-1 text-xs font-medium text-rose-300 hover:bg-rose-500/25"
                      >
                        <X className="h-3.5 w-3.5" />
                        Reject
                      </button>
                    </>
                  )}

                  {(req.approval_status === "approved" || req.approval_status === "auto_approved") &&
                    req.execution_status === "pending" && (
                      <button
                        type="button"
                        onClick={() =>
                          req.dry_run
                            ? executeMut.mutate(req.id)
                            : setConfirmExecId(req.id)
                        }
                        disabled={executeMut.isPending}
                        className="inline-flex items-center gap-1 rounded border border-blue-500/30 bg-blue-600/20 px-2.5 py-1 text-xs font-medium text-blue-300 hover:bg-blue-600/30"
                      >
                        <Play className="h-3.5 w-3.5" />
                        Execute
                      </button>
                    )}

                  <StatusBadge
                    label={req.execution_status.toUpperCase()}
                    variant={
                      req.execution_status === "succeeded"
                        ? "healthy"
                        : req.execution_status === "failed" || req.execution_status === "blocked"
                        ? "critical"
                        : "live"
                    }
                  />
                </div>
              </div>

              {req.executions.map((ex) => (
                <div
                  key={ex.id}
                  className="rounded border border-slate-800 bg-navy-950 p-2.5 text-xs text-slate-300"
                >
                  <span className="font-mono text-emerald-400">[{ex.status}]</span> {ex.output}
                </div>
              ))}
            </div>
          ))}

          {requestsQuery.data?.length === 0 && (
            <p className="text-xs text-slate-500">No recovery requests submitted yet.</p>
          )}
        </div>
      </div>

      <ConfirmDialog
        open={Boolean(confirmExecId)}
        title="Confirm Recovery Execution"
        description="This will execute an approved infrastructure recovery action and run a post-recovery health check. Proceed?"
        confirmLabel="Execute Recovery"
        variant="danger"
        onCancel={() => setConfirmExecId(null)}
        onConfirm={() => {
          if (confirmExecId) {
            executeMut.mutate(confirmExecId);
          }
          setConfirmExecId(null);
        }}
      />
    </div>
  );
};
