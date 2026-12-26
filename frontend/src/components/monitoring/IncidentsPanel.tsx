import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BrainCircuit, Clock, FileSearch, MessageSquarePlus, Plus, ShieldAlert } from "lucide-react";
import { aiApi, applicationsApi, incidentsApi, projectsApi } from "../../api/endpoints";
import { StatusBadge } from "../StatusBadge";

const STATUSES = [
  "Detected",
  "Investigating",
  "Identified",
  "Awaiting Approval",
  "Recovering",
  "Resolved",
  "Failed",
  "Closed",
];

export const IncidentsPanel: React.FC = () => {
  const qc = useQueryClient();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [statusFilter, setStatusFilter] = useState("");
  const [severityFilter, setSeverityFilter] = useState("");

  const [projectId, setProjectId] = useState("");
  const [appId, setAppId] = useState("");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [severity, setSeverity] = useState("High");
  const [noteText, setNoteText] = useState("");

  const projectsQuery = useQuery({ queryKey: ["projects"], queryFn: projectsApi.list });
  const activeProjId = projectId || projectsQuery.data?.[0]?.id || "";
  const appsQuery = useQuery({
    queryKey: ["applications", activeProjId],
    queryFn: () => applicationsApi.list(activeProjId),
    enabled: Boolean(activeProjId),
  });

  const incidentsQuery = useQuery({
    queryKey: ["incidents", statusFilter, severityFilter],
    queryFn: () =>
      incidentsApi.list({
        status_filter: statusFilter || undefined,
        severity: severityFilter || undefined,
      }),
  });

  const activeIncidentId = selectedId || incidentsQuery.data?.[0]?.id || null;

  const detailQuery = useQuery({
    queryKey: ["incident-detail", activeIncidentId],
    queryFn: () => incidentsApi.get(activeIncidentId!),
    enabled: Boolean(activeIncidentId),
  });

  const analysesQuery = useQuery({
    queryKey: ["incident-ai-analyses", activeIncidentId],
    queryFn: () => aiApi.listForIncident(activeIncidentId!),
    enabled: Boolean(activeIncidentId),
  });

  const createMut = useMutation({
    mutationFn: incidentsApi.create,
    onSuccess: (created) => {
      setTitle("");
      setDescription("");
      setSelectedId(created.id);
      qc.invalidateQueries({ queryKey: ["incidents"] });
    },
  });

  const statusMut = useMutation({
    mutationFn: ({ id, status }: { id: string; status: string }) =>
      incidentsApi.updateStatus(id, status),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["incidents"] });
      qc.invalidateQueries({ queryKey: ["incident-detail", activeIncidentId] });
    },
  });

  const investigateMut = useMutation({
    mutationFn: incidentsApi.investigate,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["incidents"] });
      qc.invalidateQueries({ queryKey: ["incident-detail", activeIncidentId] });
    },
  });

  const analyzeMut = useMutation({
    mutationFn: aiApi.analyzeIncident,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["incidents"] });
      qc.invalidateQueries({ queryKey: ["incident-detail", activeIncidentId] });
      qc.invalidateQueries({ queryKey: ["incident-ai-analyses", activeIncidentId] });
    },
  });

  const noteMut = useMutation({
    mutationFn: ({ id, message }: { id: string; message: string }) =>
      incidentsApi.addNote(id, message),
    onSuccess: () => {
      setNoteText("");
      qc.invalidateQueries({ queryKey: ["incident-detail", activeIncidentId] });
    },
  });

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeProjId || !title.trim()) return;
    createMut.mutate({
      project_id: activeProjId,
      application_id: appId || undefined,
      title: title.trim(),
      description: description.trim() || undefined,
      severity,
    });
  };

  const detail = detailQuery.data;

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Incident Management &amp; Loki Logs</h1>
          <p className="text-sm text-slate-400">
            Track incident lifecycles, correlate metrics with Loki logs, and inspect timelines.
          </p>
        </div>
        <div className="flex gap-2">
          <select
            aria-label="Filter by status"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-lg border border-slate-700 bg-navy-900 px-3 py-1.5 text-xs text-slate-200"
          >
            <option value="">All Statuses</option>
            {STATUSES.map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
          <select
            aria-label="Filter by severity"
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
            className="rounded-lg border border-slate-700 bg-navy-900 px-3 py-1.5 text-xs text-slate-200"
          >
            <option value="">All Severities</option>
            <option value="Critical">Critical</option>
            <option value="High">High</option>
            <option value="Medium">Medium</option>
            <option value="Low">Low</option>
          </select>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="space-y-4 rounded-xl border border-slate-800 bg-navy-800/80 p-5">
          <h2 className="flex items-center gap-2 text-base font-semibold text-slate-100">
            <ShieldAlert className="h-4 w-4 text-rose-400" />
            Incidents
          </h2>

          <form onSubmit={handleCreate} className="space-y-2">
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
            {appsQuery.data && appsQuery.data.length > 0 && (
              <select
                value={appId}
                onChange={(e) => setAppId(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100"
              >
                <option value="">Optional: Link application</option>
                {appsQuery.data.map((a) => (
                  <option key={a.id} value={a.id}>{a.name}</option>
                ))}
              </select>
            )}
            <input
              type="text"
              required
              placeholder="Incident title (e.g. Payment API 500 spike)"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100"
            />
            <div className="flex gap-2">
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
                disabled={!activeProjId || createMut.isPending}
                className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-lg bg-blue-600 px-3 py-2 text-xs font-semibold text-white hover:bg-blue-500 disabled:opacity-50"
              >
                <Plus className="h-3.5 w-3.5" />
                Report Incident
              </button>
            </div>
          </form>

          <div className="space-y-2 pt-2">
            {(incidentsQuery.data || []).map((inc) => (
              <button
                key={inc.id}
                type="button"
                onClick={() => setSelectedId(inc.id)}
                className={`w-full rounded-lg border p-3 text-left transition-colors ${
                  inc.id === activeIncidentId
                    ? "border-blue-500/40 bg-blue-600/10"
                    : "border-slate-800 bg-navy-900/60 hover:border-slate-700"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="truncate text-sm font-medium text-slate-100">{inc.title}</span>
                  <StatusBadge
                    label={inc.severity}
                    variant={inc.severity === "Critical" ? "critical" : "degraded"}
                  />
                </div>
                <p className="mt-1 text-xs text-slate-400">
                  {inc.status} • {new Date(inc.first_detected_at).toLocaleString()}
                </p>
              </button>
            ))}
            {incidentsQuery.data?.length === 0 && (
              <p className="text-xs text-slate-500">No incidents match the current filters.</p>
            )}
          </div>
        </div>

        <div className="space-y-5 rounded-xl border border-slate-800 bg-navy-800/80 p-5 lg:col-span-2">
          {!detail ? (
            <p className="text-xs text-slate-400">Select or report an incident to view details and timeline.</p>
          ) : (
            <>
              <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-800 pb-4">
                <div>
                  <div className="flex items-center gap-2">
                    <h2 className="text-lg font-bold text-slate-100">{detail.title}</h2>
                    <StatusBadge
                      label={detail.severity}
                      variant={detail.severity === "Critical" ? "critical" : "degraded"}
                    />
                  </div>
                  <p className="mt-1 text-xs text-slate-400">
                    Source: {detail.detection_source} • Detected:{" "}
                    {new Date(detail.first_detected_at).toLocaleString()}
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <select
                    aria-label="Update incident status"
                    value={detail.status}
                    onChange={(e) => statusMut.mutate({ id: detail.id, status: e.target.value })}
                    className="rounded-lg border border-slate-700 bg-navy-950 px-3 py-1.5 text-xs text-slate-100"
                  >
                    {STATUSES.map((s) => (
                      <option key={s} value={s}>{s}</option>
                    ))}
                  </select>
                  <button
                    type="button"
                    onClick={() => investigateMut.mutate(detail.id)}
                    disabled={investigateMut.isPending}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-violet-500/30 bg-violet-600/15 px-3 py-1.5 text-xs font-medium text-violet-300 hover:bg-violet-600/25 disabled:opacity-50"
                  >
                    <FileSearch className="h-3.5 w-3.5" />
                    Correlate Metrics &amp; Loki Logs
                  </button>
                  <button
                    type="button"
                    onClick={() => analyzeMut.mutate(detail.id)}
                    disabled={analyzeMut.isPending}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-blue-500/30 bg-blue-600/20 px-3 py-1.5 text-xs font-medium text-blue-300 hover:bg-blue-600/30 disabled:opacity-50"
                  >
                    <BrainCircuit className="h-3.5 w-3.5" />
                    {analyzeMut.isPending ? "Analyzing..." : "Run AI Root Cause Analysis"}
                  </button>
                </div>
              </div>

              {analysesQuery.data && analysesQuery.data.length > 0 && (
                <div className="rounded-xl border border-blue-500/30 bg-navy-900/90 p-4 space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="flex items-center gap-2 text-sm font-semibold text-blue-300">
                      <BrainCircuit className="h-4 w-4" />
                      AI Root Cause Analysis ({analysesQuery.data[0].model_name})
                    </h3>
                    <StatusBadge
                      label={analysesQuery.data[0].status.toUpperCase()}
                      variant={
                        analysesQuery.data[0].status === "completed"
                          ? "healthy"
                          : "degraded"
                      }
                    />
                  </div>

                  {analysesQuery.data[0].status !== "completed" ? (
                    <p className="text-xs text-amber-300">
                      {analysesQuery.data[0].error_message || "AI analysis did not complete."}
                    </p>
                  ) : (
                    <>
                      {analysesQuery.data[0].summary && (
                        <p className="text-xs text-slate-200">{analysesQuery.data[0].summary}</p>
                      )}

                      {analysesQuery.data[0].hypotheses.length > 0 && (
                        <div className="space-y-2">
                          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                            Hypotheses
                          </p>
                          {analysesQuery.data[0].hypotheses.map((h, i) => (
                            <div
                              key={i}
                              className="rounded-lg border border-slate-800 bg-navy-950/70 p-3 text-xs"
                            >
                              <div className="flex items-center justify-between gap-2">
                                <span className="font-semibold text-slate-100">{h.cause}</span>
                                <StatusBadge
                                  label={`${Math.round(h.confidence * 100)}% confidence`}
                                  variant="live"
                                />
                              </div>
                              <p className="mt-1 text-slate-300">{h.reasoning}</p>
                              {h.evidence_cited.length > 0 && (
                                <p className="mt-1 text-[11px] text-slate-400">
                                  Evidence: {h.evidence_cited.join("; ")}
                                </p>
                              )}
                            </div>
                          ))}
                        </div>
                      )}

                      {analysesQuery.data[0].uncertainty_notes && (
                        <div className="rounded-lg border border-amber-500/20 bg-amber-500/10 p-2.5 text-xs text-amber-200">
                          <strong>Uncertainty &amp; Missing Evidence:</strong>{" "}
                          {analysesQuery.data[0].uncertainty_notes}
                        </div>
                      )}

                      {analysesQuery.data[0].recommended_actions.length > 0 && (
                        <div className="space-y-1.5">
                          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                            Recommended Actions
                          </p>
                          {analysesQuery.data[0].recommended_actions.map((act, i) => (
                            <div
                              key={i}
                              className="flex items-start justify-between gap-2 rounded border border-slate-800 bg-navy-950/50 p-2 text-xs"
                            >
                              <div>
                                <p className="font-medium text-slate-100">{act.action}</p>
                                <p className="text-slate-400">{act.rationale}</p>
                              </div>
                              <StatusBadge
                                label={`${act.risk_level} Risk`}
                                variant={act.risk_level === "High" ? "critical" : "degraded"}
                              />
                            </div>
                          ))}
                        </div>
                      )}
                    </>
                  )}
                </div>
              )}

              <div>
                <h3 className="mb-2 flex items-center gap-1.5 text-sm font-semibold text-slate-200">
                  <Clock className="h-4 w-4 text-blue-400" />
                  Incident Timeline
                </h3>
                <div className="space-y-2">
                  {detail.events.map((ev) => (
                    <div
                      key={ev.id}
                      className="rounded-lg border border-slate-800 bg-navy-900/70 px-3 py-2 text-xs"
                    >
                      <div className="flex justify-between text-slate-400">
                        <span className="font-mono text-[11px] text-blue-400">{ev.event_type}</span>
                        <span>{new Date(ev.created_at).toLocaleString()}</span>
                      </div>
                      <p className="mt-1 text-slate-200">{ev.message}</p>
                    </div>
                  ))}
                </div>

                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    if (!noteText.trim()) return;
                    noteMut.mutate({ id: detail.id, message: noteText.trim() });
                  }}
                  className="mt-3 flex gap-2"
                >
                  <input
                    type="text"
                    placeholder="Add investigation note to timeline..."
                    value={noteText}
                    onChange={(e) => setNoteText(e.target.value)}
                    className="flex-1 rounded-lg border border-slate-700 bg-navy-950 px-3 py-1.5 text-xs text-slate-100"
                  />
                  <button
                    type="submit"
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-navy-900 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-navy-700"
                  >
                    <MessageSquarePlus className="h-3.5 w-3.5" />
                    Add Note
                  </button>
                </form>
              </div>

              <div>
                <h3 className="mb-2 text-sm font-semibold text-slate-200">
                  Correlated Evidence (Metrics &amp; Loki Logs)
                </h3>
                <div className="space-y-2">
                  {detail.evidence.map((item) => (
                    <div
                      key={item.id}
                      className="rounded-lg border border-slate-800 bg-navy-900/70 p-3 text-xs"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-medium text-slate-200">{item.summary}</span>
                        <StatusBadge label={item.source} variant="live" />
                      </div>
                      <pre className="mt-2 max-h-40 overflow-auto rounded bg-navy-950 p-2 text-[11px] text-slate-400">
                        {item.payload_json}
                      </pre>
                    </div>
                  ))}
                  {detail.evidence.length === 0 && (
                    <p className="text-xs text-slate-500">
                      No evidence attached yet. Click &quot;Correlate Metrics &amp; Loki Logs&quot; above.
                    </p>
                  )}
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
