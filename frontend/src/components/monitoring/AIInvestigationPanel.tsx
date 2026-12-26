import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, BrainCircuit, CheckCircle2, HelpCircle } from "lucide-react";
import { aiApi, incidentsApi } from "../../api/endpoints";
import { StatusBadge } from "../StatusBadge";
import { EmptyState } from "../ui/EmptyState";
import { PageHeader } from "../ui/PageHeader";

export const AIInvestigationPanel: React.FC = () => {
  const qc = useQueryClient();
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const incidentsQuery = useQuery({
    queryKey: ["incidents"],
    queryFn: () => incidentsApi.list(),
  });

  const activeId = selectedId || incidentsQuery.data?.[0]?.id || null;

  const detailQuery = useQuery({
    queryKey: ["incident-detail", activeId],
    queryFn: () => incidentsApi.get(activeId!),
    enabled: Boolean(activeId),
  });

  const analysesQuery = useQuery({
    queryKey: ["incident-ai-analyses", activeId],
    queryFn: () => aiApi.listForIncident(activeId!),
    enabled: Boolean(activeId),
  });

  const analyzeMut = useMutation({
    mutationFn: aiApi.analyzeIncident,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["incident-ai-analyses", activeId] });
      qc.invalidateQueries({ queryKey: ["incident-detail", activeId] });
    },
  });

  const latest = analysesQuery.data?.[0];

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <PageHeader
        title="AI Root Cause Investigation"
        description="Analyze verified incident logs and metrics with local Ollama inference. AI hypotheses are clearly separated from confirmed facts."
        helperTip="Tip: Correlate metrics & Loki logs on an incident first so the AI model has real evidence to cite."
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="space-y-3 rounded-xl border border-slate-800 bg-navy-800/80 p-5">
          <h2 className="text-sm font-semibold text-slate-100">Select Incident</h2>
          <div className="space-y-2">
            {(incidentsQuery.data || []).map((inc) => (
              <button
                key={inc.id}
                type="button"
                onClick={() => setSelectedId(inc.id)}
                className={`w-full rounded-lg border p-3 text-left transition-colors ${
                  inc.id === activeId
                    ? "border-cyan-500/40 bg-cyan-500/10"
                    : "border-slate-800 bg-navy-900/60 hover:border-slate-700"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="truncate text-xs font-semibold text-slate-100">{inc.title}</span>
                  <StatusBadge label={inc.severity} variant={inc.severity === "Critical" ? "critical" : "degraded"} />
                </div>
                <p className="mt-1 text-[11px] text-slate-400">{inc.status}</p>
              </button>
            ))}
            {(!incidentsQuery.data || incidentsQuery.data.length === 0) && (
              <p className="text-xs text-slate-500">No incidents available to investigate.</p>
            )}
          </div>
        </div>

        <div className="space-y-5 rounded-xl border border-slate-800 bg-navy-800/80 p-5 lg:col-span-2">
          {!activeId ? (
            <EmptyState
              icon={BrainCircuit}
              title="No incident selected"
              description="Create or trigger an incident first, then run AI Root Cause Analysis here."
            />
          ) : (
            <>
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-4">
                <div>
                  <h2 className="text-base font-bold text-slate-100">
                    {detailQuery.data?.title || "Loading incident..."}
                  </h2>
                  <p className="text-xs text-slate-400">
                    Attached evidence items: {detailQuery.data?.evidence.length ?? 0}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => analyzeMut.mutate(activeId)}
                  disabled={analyzeMut.isPending}
                  className="inline-flex items-center gap-2 rounded-lg bg-cyan-600 px-4 py-2 text-xs font-semibold text-white hover:bg-cyan-500 disabled:opacity-50"
                >
                  <BrainCircuit className="h-4 w-4" />
                  {analyzeMut.isPending ? "Running Ollama RCA..." : "Run AI Investigation"}
                </button>
              </div>

              {!latest ? (
                <EmptyState
                  icon={BrainCircuit}
                  title="No AI analysis run yet"
                  description="Click 'Run AI Investigation' to have the local Ollama model analyze verified evidence."
                />
              ) : latest.status !== "completed" ? (
                <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-xs text-amber-200">
                  <p className="font-semibold">AI Provider Status: {latest.status}</p>
                  <p className="mt-1">{latest.error_message}</p>
                </div>
              ) : (
                <div className="space-y-4">
                  <div className="rounded-lg border border-slate-800 bg-navy-900/70 p-4">
                    <p className="text-[11px] font-semibold uppercase tracking-wider text-cyan-400">
                      Incident Summary ({latest.model_name})
                    </p>
                    <p className="mt-1 text-sm text-slate-100">{latest.summary}</p>
                  </div>

                  <div className="space-y-2">
                    <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                      AI Hypotheses (Unconfirmed — Requires Verification)
                    </p>
                    {latest.hypotheses.map((h, idx) => (
                      <div key={idx} className="rounded-lg border border-slate-800 bg-navy-900/70 p-4 text-xs">
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-semibold text-slate-100">{h.cause}</span>
                          <StatusBadge label={`${Math.round(h.confidence * 100)}% confidence`} variant="live" />
                        </div>
                        <p className="mt-1.5 text-slate-300">{h.reasoning}</p>
                        {h.evidence_cited.length > 0 && (
                          <p className="mt-2 flex items-center gap-1.5 text-[11px] text-emerald-400">
                            <CheckCircle2 className="h-3.5 w-3.5" />
                            Cited evidence: {h.evidence_cited.join(" • ")}
                          </p>
                        )}
                      </div>
                    ))}
                  </div>

                  {latest.uncertainty_notes && (
                    <div className="flex items-start gap-2.5 rounded-lg border border-amber-500/30 bg-amber-500/10 p-3.5 text-xs text-amber-200">
                      <HelpCircle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
                      <div>
                        <p className="font-semibold">Limitations &amp; Missing Evidence</p>
                        <p className="mt-0.5">{latest.uncertainty_notes}</p>
                      </div>
                    </div>
                  )}

                  {latest.recommended_actions.length > 0 && (
                    <div className="space-y-2">
                      <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                        Recommended Next Steps
                      </p>
                      {latest.recommended_actions.map((act, idx) => (
                        <div key={idx} className="flex items-start justify-between gap-3 rounded-lg border border-slate-800 bg-navy-900/70 p-3 text-xs">
                          <div>
                            <p className="font-semibold text-slate-100">{act.action}</p>
                            <p className="mt-0.5 text-slate-400">{act.rationale}</p>
                          </div>
                          <StatusBadge
                            label={`${act.risk_level} Risk`}
                            variant={act.risk_level === "High" ? "critical" : "degraded"}
                          />
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {detailQuery.data && detailQuery.data.evidence.length > 0 && (
                <div className="space-y-2 pt-2">
                  <p className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                    <AlertTriangle className="h-3.5 w-3.5 text-cyan-400" />
                    Verified Observed Evidence (Raw DB Records)
                  </p>
                  {detailQuery.data.evidence.map((ev) => (
                    <div key={ev.id} className="rounded border border-slate-800 bg-navy-950/70 p-2.5 text-xs">
                      <span className="font-medium text-slate-200">{ev.summary}</span>
                      <span className="ml-2 text-[11px] text-slate-500">({ev.source})</span>
                    </div>
                  ))}
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
};
