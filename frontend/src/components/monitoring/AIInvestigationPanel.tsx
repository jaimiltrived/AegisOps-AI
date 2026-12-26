import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  Award,
  BellRing,
  BookOpen,
  BrainCircuit,
  CheckCircle2,
  Cpu,
  Download,
  FileText,
  HelpCircle,
  MessageSquare,
  Rocket,
  ScrollText,
  ShieldAlert,
} from "lucide-react";
import { aiApi, incidentsApi, projectsApi } from "../../api/endpoints";
import { StatusBadge } from "../StatusBadge";
import { EmptyState } from "../ui/EmptyState";
import { PageHeader } from "../ui/PageHeader";

type AIToolTab =
  | "rca"
  | "copilot"
  | "postmortem"
  | "logs"
  | "security"
  | "runbook"
  | "deploy-risk"
  | "capacity"
  | "alert-tuning"
  | "reliability";

export const AIInvestigationPanel: React.FC = () => {
  const qc = useQueryClient();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [toolTab, setToolTab] = useState<AIToolTab>("rca");
  const [copilotQuestion, setCopilotQuestion] = useState("");
  const [logQuery, setLogQuery] = useState("");
  const [runbookScenario, setRunbookScenario] = useState("");

  const projectsQuery = useQuery({
    queryKey: ["projects"],
    queryFn: projectsApi.list,
  });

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

  const copilotMut = useMutation({ mutationFn: aiApi.copilot });
  const postmortemMut = useMutation({ mutationFn: aiApi.postmortem });
  const logSummaryMut = useMutation({ mutationFn: aiApi.logSummary });
  const securityTriageMut = useMutation({ mutationFn: aiApi.securityTriage });
  const runbookMut = useMutation({ mutationFn: aiApi.runbook });
  const deployRiskMut = useMutation({ mutationFn: aiApi.deploymentRisk });
  const capacityMut = useMutation({ mutationFn: aiApi.capacityAdvisor });
  const alertTuningMut = useMutation({ mutationFn: aiApi.alertTuning });
  const reliabilityMut = useMutation({ mutationFn: aiApi.reliabilityBrief });

  const activeProjectId =
    detailQuery.data?.project_id || projectsQuery.data?.[0]?.id || undefined;

  const latest = analysesQuery.data?.[0];

  const handleDownloadPostmortem = () => {
    const md = postmortemMut.data?.markdown_report;
    if (!md) return;
    const blob = new Blob([md], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `postmortem-${activeId || "incident"}.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <PageHeader
        title="AI SRE Intelligence"
        description="Evidence-grounded Root Cause Analysis, SRE Copilot Q&A, Postmortem Generation, Log Anomaly Summary, CVE Triage, and Runbooks via Ollama."
        helperTip="All AI outputs cite verified database records and never execute shell commands."
      />

      <div className="flex flex-wrap gap-2 border-b border-slate-800 pb-3">
        {(
          [
            { id: "rca", label: "Root Cause Analysis", icon: BrainCircuit },
            { id: "copilot", label: "SRE Copilot Q&A", icon: MessageSquare },
            { id: "postmortem", label: "Postmortem Report", icon: FileText },
            { id: "logs", label: "Log Anomaly Summary", icon: ScrollText },
            { id: "security", label: "Security CVE Triage", icon: ShieldAlert },
            { id: "runbook", label: "Runbook Generator", icon: BookOpen },
            { id: "deploy-risk", label: "Deployment Risk", icon: Rocket },
            { id: "capacity", label: "Capacity & FinOps", icon: Cpu },
            { id: "alert-tuning", label: "Alert Tuning", icon: BellRing },
            { id: "reliability", label: "Reliability Brief", icon: Award },
          ] as { id: AIToolTab; label: string; icon: React.ComponentType<{ className?: string }> }[]
        ).map((t) => {
          const Icon = t.icon;
          const active = toolTab === t.id;
          return (
            <button
              key={t.id}
              type="button"
              onClick={() => setToolTab(t.id)}
              className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors ${
                active
                  ? "border-blue-500/40 bg-blue-600/20 text-cyan-200"
                  : "border-slate-800 bg-navy-900 text-slate-400 hover:text-slate-200"
              }`}
            >
              <Icon className="h-3.5 w-3.5" />
              {t.label}
            </button>
          );
        })}
      </div>

      {toolTab !== "rca" && (
        <div className="space-y-4 rounded-xl border border-slate-800 bg-navy-900 p-5">
          {toolTab === "copilot" && (
            <div className="space-y-4">
              <h3 className="text-sm font-semibold text-slate-100">AI SRE Copilot Q&A</h3>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  if (!copilotQuestion.trim()) return;
                  copilotMut.mutate({
                    question: copilotQuestion.trim(),
                    incident_id: activeId || undefined,
                    project_id: activeProjectId,
                  });
                }}
                className="flex flex-wrap gap-2"
              >
                <input
                  type="text"
                  value={copilotQuestion}
                  onChange={(e) => setCopilotQuestion(e.target.value)}
                  placeholder="Ask about recent incidents, alerts, or health status..."
                  className="min-w-[260px] flex-1 rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100 focus:border-blue-500 focus:outline-none"
                />
                <button
                  type="submit"
                  disabled={copilotMut.isPending}
                  className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-500 disabled:opacity-50"
                >
                  {copilotMut.isPending ? "Thinking..." : "Ask Copilot"}
                </button>
              </form>
              {copilotMut.data && (
                <div className="rounded-lg border border-slate-800 bg-navy-950/80 p-4 text-xs">
                  {copilotMut.data.status !== "completed" ? (
                    <p className="text-amber-400">{copilotMut.data.error_message}</p>
                  ) : (
                    <>
                      <p className="text-sm text-slate-100">{copilotMut.data.answer}</p>
                      {copilotMut.data.cited_records.length > 0 && (
                        <p className="mt-2 text-emerald-400">
                          Cited: {copilotMut.data.cited_records.join(" • ")}
                        </p>
                      )}
                      {copilotMut.data.limitations && (
                        <p className="mt-1 text-slate-400">{copilotMut.data.limitations}</p>
                      )}
                    </>
                  )}
                </div>
              )}
            </div>
          )}

          {toolTab === "postmortem" && (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-sm font-semibold text-slate-100">
                  AI Postmortem &amp; Executive Report
                </h3>
                <div className="flex gap-2">
                  <button
                    type="button"
                    disabled={!activeId || postmortemMut.isPending}
                    onClick={() => activeId && postmortemMut.mutate(activeId)}
                    className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-500 disabled:opacity-50"
                  >
                    {postmortemMut.isPending ? "Generating..." : "Generate Postmortem"}
                  </button>
                  {postmortemMut.data?.markdown_report && (
                    <button
                      type="button"
                      onClick={handleDownloadPostmortem}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-navy-800 px-3 py-2 text-xs text-slate-200 hover:bg-navy-700"
                    >
                      <Download className="h-3.5 w-3.5" />
                      Download .md
                    </button>
                  )}
                </div>
              </div>
              {postmortemMut.data && (
                <div className="rounded-lg border border-slate-800 bg-navy-950/80 p-4 text-xs">
                  {postmortemMut.data.status !== "completed" ? (
                    <p className="text-amber-400">{postmortemMut.data.error_message}</p>
                  ) : (
                    <pre className="max-h-96 overflow-auto whitespace-pre-wrap font-mono text-xs text-slate-200">
                      {postmortemMut.data.markdown_report}
                    </pre>
                  )}
                </div>
              )}
            </div>
          )}

          {toolTab === "logs" && (
            <div className="space-y-4">
              <h3 className="text-sm font-semibold text-slate-100">
                AI Log Anomaly &amp; Pattern Summarizer
              </h3>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  if (!activeProjectId) return;
                  logSummaryMut.mutate({
                    project_id: activeProjectId,
                    incident_id: activeId || undefined,
                    query: logQuery.trim() || undefined,
                  });
                }}
                className="flex flex-wrap gap-2"
              >
                <input
                  type="text"
                  value={logQuery}
                  onChange={(e) => setLogQuery(e.target.value)}
                  placeholder='Optional LogQL query (e.g. {job="aegisops"})'
                  className="min-w-[260px] flex-1 rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100 focus:border-blue-500 focus:outline-none"
                />
                <button
                  type="submit"
                  disabled={!activeProjectId || logSummaryMut.isPending}
                  className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-500 disabled:opacity-50"
                >
                  {logSummaryMut.isPending ? "Analyzing..." : "Summarize Logs"}
                </button>
              </form>
              {logSummaryMut.data && (
                <div className="space-y-2 rounded-lg border border-slate-800 bg-navy-950/80 p-4 text-xs">
                  {logSummaryMut.data.status !== "completed" ? (
                    <p className="text-amber-400">{logSummaryMut.data.error_message}</p>
                  ) : (
                    <>
                      <p className="text-sm text-slate-100">{logSummaryMut.data.summary}</p>
                      <p className="text-slate-400">
                        Anomalies: {logSummaryMut.data.anomalies.join(" • ") || "None"}
                      </p>
                      <p className="text-slate-400">
                        Recommended checks: {logSummaryMut.data.recommended_checks.join(" • ")}
                      </p>
                    </>
                  )}
                </div>
              )}
            </div>
          )}

          {toolTab === "security" && (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-slate-100">
                  AI Security CVE Triage Advisor
                </h3>
                <button
                  type="button"
                  disabled={!activeProjectId || securityTriageMut.isPending}
                  onClick={() =>
                    activeProjectId && securityTriageMut.mutate({ project_id: activeProjectId })
                  }
                  className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-500 disabled:opacity-50"
                >
                  {securityTriageMut.isPending ? "Triaging..." : "Triage Latest Scan"}
                </button>
              </div>
              {securityTriageMut.data && (
                <div className="space-y-2 rounded-lg border border-slate-800 bg-navy-950/80 p-4 text-xs">
                  {securityTriageMut.data.status !== "completed" ? (
                    <p className="text-amber-400">{securityTriageMut.data.error_message}</p>
                  ) : (
                    <>
                      <p className="text-sm text-slate-100">{securityTriageMut.data.risk_summary}</p>
                      {securityTriageMut.data.priority_items.map((item, idx) => (
                        <div key={idx} className="rounded border border-slate-800 bg-navy-900 p-2.5">
                          <span className="font-semibold text-slate-100">
                            {item.vulnerability_id} ({item.package_name}) — {item.severity}
                          </span>
                          <p className="mt-0.5 text-slate-400">{item.recommendation}</p>
                        </div>
                      ))}
                    </>
                  )}
                </div>
              )}
            </div>
          )}

          {toolTab === "runbook" && (
            <div className="space-y-4">
              <h3 className="text-sm font-semibold text-slate-100">
                AI SRE Runbook &amp; SOP Generator
              </h3>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  if (!activeProjectId) return;
                  runbookMut.mutate({
                    project_id: activeProjectId,
                    incident_id: activeId || undefined,
                    scenario: runbookScenario.trim() || undefined,
                  });
                }}
                className="flex flex-wrap gap-2"
              >
                <input
                  type="text"
                  value={runbookScenario}
                  onChange={(e) => setRunbookScenario(e.target.value)}
                  placeholder="Optional scenario (e.g., PostgreSQL connection exhaustion)"
                  className="min-w-[260px] flex-1 rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100 focus:border-blue-500 focus:outline-none"
                />
                <button
                  type="submit"
                  disabled={!activeProjectId || runbookMut.isPending}
                  className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-500 disabled:opacity-50"
                >
                  {runbookMut.isPending ? "Generating..." : "Generate Runbook"}
                </button>
              </form>
              {runbookMut.data && (
                <div className="space-y-2 rounded-lg border border-slate-800 bg-navy-950/80 p-4 text-xs">
                  {runbookMut.data.status !== "completed" ? (
                    <p className="text-amber-400">{runbookMut.data.error_message}</p>
                  ) : (
                    <>
                      <p className="text-sm font-semibold text-slate-100">{runbookMut.data.title}</p>
                      <p className="font-semibold text-slate-300">Steps:</p>
                      <ol className="list-inside list-decimal space-y-1 text-slate-300">
                        {runbookMut.data.steps.map((s, i) => (
                          <li key={i}>{s}</li>
                        ))}
                      </ol>
                      {runbookMut.data.safety_warnings && (
                        <p className="text-amber-400">{runbookMut.data.safety_warnings}</p>
                      )}
                    </>
                  )}
                </div>
              )}
            </div>
          )}

          {toolTab === "deploy-risk" && (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-slate-100">
                  AI Deployment Risk &amp; Change Analyzer
                </h3>
                <button
                  type="button"
                  disabled={!activeProjectId || deployRiskMut.isPending}
                  onClick={() =>
                    activeProjectId && deployRiskMut.mutate({ project_id: activeProjectId })
                  }
                  className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-500 disabled:opacity-50"
                >
                  {deployRiskMut.isPending ? "Evaluating..." : "Analyze Deployment Risk"}
                </button>
              </div>
              {deployRiskMut.data && (
                <div className="space-y-2 rounded-lg border border-slate-800 bg-navy-950/80 p-4 text-xs">
                  {deployRiskMut.data.status !== "completed" ? (
                    <p className="text-amber-400">{deployRiskMut.data.error_message}</p>
                  ) : (
                    <>
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-semibold text-slate-100">
                          Risk Score: {deployRiskMut.data.risk_score ?? "N/A"}/100
                        </span>
                        <StatusBadge
                          label={deployRiskMut.data.risk_level || "UNKNOWN"}
                          variant={
                            deployRiskMut.data.risk_level === "High" ||
                            deployRiskMut.data.risk_level === "Critical"
                              ? "critical"
                              : "degraded"
                          }
                        />
                      </div>
                      <p className="text-slate-200">{deployRiskMut.data.summary}</p>
                      <p className="text-slate-400">
                        Factors: {deployRiskMut.data.risk_factors.join(" • ") || "None"}
                      </p>
                      <p className="text-slate-400">
                        Pre-deploy checks: {deployRiskMut.data.pre_deploy_checks.join(" • ")}
                      </p>
                    </>
                  )}
                </div>
              )}
            </div>
          )}

          {toolTab === "capacity" && (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-slate-100">
                  AI Capacity &amp; Cost Optimization Advisor
                </h3>
                <button
                  type="button"
                  disabled={!activeProjectId || capacityMut.isPending}
                  onClick={() =>
                    activeProjectId && capacityMut.mutate({ project_id: activeProjectId })
                  }
                  className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-500 disabled:opacity-50"
                >
                  {capacityMut.isPending ? "Analyzing..." : "Analyze Capacity & Costs"}
                </button>
              </div>
              {capacityMut.data && (
                <div className="space-y-2 rounded-lg border border-slate-800 bg-navy-950/80 p-4 text-xs">
                  {capacityMut.data.status !== "completed" ? (
                    <p className="text-amber-400">{capacityMut.data.error_message}</p>
                  ) : (
                    <>
                      <p className="text-sm text-slate-100">{capacityMut.data.summary}</p>
                      <ul className="list-inside list-disc space-y-1 text-slate-300">
                        {capacityMut.data.rightsizing_recommendations.map((r, i) => (
                          <li key={i}>{r}</li>
                        ))}
                      </ul>
                      {capacityMut.data.estimated_monthly_savings_note && (
                        <p className="text-emerald-400">
                          {capacityMut.data.estimated_monthly_savings_note}
                        </p>
                      )}
                    </>
                  )}
                </div>
              )}
            </div>
          )}

          {toolTab === "alert-tuning" && (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-slate-100">
                  AI Alert Noise &amp; Deduplication Advisor
                </h3>
                <button
                  type="button"
                  disabled={!activeProjectId || alertTuningMut.isPending}
                  onClick={() =>
                    activeProjectId && alertTuningMut.mutate({ project_id: activeProjectId })
                  }
                  className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-500 disabled:opacity-50"
                >
                  {alertTuningMut.isPending ? "Auditing..." : "Audit Alert Rules"}
                </button>
              </div>
              {alertTuningMut.data && (
                <div className="space-y-2 rounded-lg border border-slate-800 bg-navy-950/80 p-4 text-xs">
                  {alertTuningMut.data.status !== "completed" ? (
                    <p className="text-amber-400">{alertTuningMut.data.error_message}</p>
                  ) : (
                    <>
                      <p className="text-sm text-slate-100">{alertTuningMut.data.summary}</p>
                      <p className="text-slate-400">
                        Noisy rules: {alertTuningMut.data.noisy_rules.join(" • ") || "None"}
                      </p>
                      <ul className="list-inside list-disc space-y-1 text-slate-300">
                        {alertTuningMut.data.tuning_recommendations.map((t, i) => (
                          <li key={i}>{t}</li>
                        ))}
                      </ul>
                    </>
                  )}
                </div>
              )}
            </div>
          )}

          {toolTab === "reliability" && (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-slate-100">
                  AI Executive Reliability Briefing
                </h3>
                <button
                  type="button"
                  disabled={!activeProjectId || reliabilityMut.isPending}
                  onClick={() =>
                    activeProjectId && reliabilityMut.mutate({ project_id: activeProjectId })
                  }
                  className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-500 disabled:opacity-50"
                >
                  {reliabilityMut.isPending ? "Drafting..." : "Generate Reliability Brief"}
                </button>
              </div>
              {reliabilityMut.data && (
                <div className="space-y-2 rounded-lg border border-slate-800 bg-navy-950/80 p-4 text-xs">
                  {reliabilityMut.data.status !== "completed" ? (
                    <p className="text-amber-400">{reliabilityMut.data.error_message}</p>
                  ) : (
                    <>
                      <p className="text-sm font-semibold text-slate-100">
                        {reliabilityMut.data.headline}
                      </p>
                      <p className="text-cyan-300">SLO Status: {reliabilityMut.data.slo_status}</p>
                      <p className="text-emerald-400">
                        Wins: {reliabilityMut.data.key_wins.join(" • ") || "None"}
                      </p>
                      <p className="text-amber-400">
                        Risks: {reliabilityMut.data.top_risks.join(" • ") || "None"}
                      </p>
                      <p className="text-slate-300">
                        Priorities: {reliabilityMut.data.priorities.join(" • ")}
                      </p>
                    </>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {toolTab === "rca" && (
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
      )}
    </div>
  );
};
