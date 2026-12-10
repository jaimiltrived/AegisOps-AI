import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ExternalLink, ShieldAlert } from "lucide-react";
import { systemApi } from "../api/endpoints";
import { Navbar } from "../components/Navbar";
import { Sidebar, type DashboardTab } from "../components/Sidebar";
import { StatusBadge } from "../components/StatusBadge";
import { AlertsPanel } from "../components/monitoring/AlertsPanel";
import { ContainersPanel } from "../components/monitoring/ContainersPanel";
import { OverviewPanel } from "../components/monitoring/OverviewPanel";
import { ProjectsPanel } from "../components/monitoring/ProjectsPanel";
import { useAuth } from "../context/AuthContext";

const ROADMAP_PHASES = [
  { phase: "Phase 1", title: "Foundation & Auth (v0.1.0)", status: "Completed" },
  { phase: "Phase 2", title: "Application, Docker & Prometheus Monitoring (v0.2.0)", status: "Completed" },
  { phase: "Phase 3", title: "Incident Management & Loki Logs (v0.3.0)", status: "Next" },
  { phase: "Phase 4", title: "AI Root Cause Analysis via Ollama (v0.4.0)", status: "Planned" },
  { phase: "Phase 5", title: "Controlled Self-Healing Engine (v0.5.0)", status: "Planned" },
  { phase: "Phase 6", title: "CI/CD & Trivy Security Scanning (v0.6.0)", status: "Planned" },
];

export const DashboardPage: React.FC = () => {
  const { user, logout } = useAuth();
  const qc = useQueryClient();
  const [activeTab, setActiveTab] = useState<DashboardTab>("overview");

  const healthQuery = useQuery({
    queryKey: ["system-health"],
    queryFn: systemApi.health,
    refetchInterval: 30000,
  });

  const handleRefresh = () => {
    healthQuery.refetch();
    qc.invalidateQueries({ queryKey: ["monitoring-overview"] });
    qc.invalidateQueries({ queryKey: ["monitoring-containers"] });
    qc.invalidateQueries({ queryKey: ["monitoring-metrics"] });
    qc.invalidateQueries({ queryKey: ["monitoring-alerts"] });
  };

  if (!user) return null;

  const apiDocsUrl = (
    import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1"
  ).replace(/\/api\/v1\/?$/, "/docs");

  return (
    <div className="flex min-h-screen bg-navy-950 text-slate-100">
      <Sidebar activeTab={activeTab} onSelectTab={setActiveTab} />

      <div className="flex flex-1 flex-col overflow-hidden">
        <Navbar
          user={user}
          health={healthQuery.data}
          isRefreshing={healthQuery.isFetching}
          onRefresh={handleRefresh}
          onLogout={logout}
        />

        <main className="flex-1 overflow-y-auto p-6">
          {activeTab === "overview" && <OverviewPanel />}
          {activeTab === "projects" && <ProjectsPanel />}
          {activeTab === "containers" && <ContainersPanel />}
          {activeTab === "alerts" && <AlertsPanel />}

          {activeTab === "account" && (
            <div className="mx-auto max-w-3xl space-y-6">
              <div>
                <h1 className="text-2xl font-bold text-slate-100">Identity &amp; RBAC</h1>
                <p className="text-sm text-slate-400">
                  Live profile and role-based access control details from `/api/v1/auth/me`.
                </p>
              </div>
              <div className="rounded-xl border border-slate-800 bg-navy-800/80 p-6">
                <dl className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                  <div>
                    <dt className="text-xs text-slate-400">Full Name</dt>
                    <dd className="mt-1 text-sm font-medium text-slate-100">{user.full_name}</dd>
                  </div>
                  <div>
                    <dt className="text-xs text-slate-400">Username</dt>
                    <dd className="mt-1 text-sm font-medium text-slate-100">{user.username}</dd>
                  </div>
                  <div>
                    <dt className="text-xs text-slate-400">Email</dt>
                    <dd className="mt-1 text-sm font-medium text-slate-100">{user.email}</dd>
                  </div>
                  <div>
                    <dt className="text-xs text-slate-400">Assigned Role</dt>
                    <dd className="mt-1">
                      <StatusBadge label={user.role} variant="live" />
                    </dd>
                  </div>
                  <div>
                    <dt className="text-xs text-slate-400">Account Status</dt>
                    <dd className="mt-1">
                      <StatusBadge
                        label={user.is_active ? "Active" : "Disabled"}
                        variant={user.is_active ? "healthy" : "critical"}
                      />
                    </dd>
                  </div>
                  <div>
                    <dt className="text-xs text-slate-400">User ID</dt>
                    <dd className="mt-1 font-mono text-xs text-slate-300">{user.id}</dd>
                  </div>
                </dl>
              </div>
            </div>
          )}

          {activeTab === "roadmap" && (
            <div className="mx-auto max-w-4xl space-y-6">
              <div className="flex flex-wrap items-center justify-between gap-4">
                <div>
                  <h1 className="text-2xl font-bold text-slate-100">
                    Development Roadmap &amp; API Docs
                  </h1>
                  <p className="text-sm text-slate-400">
                    Incremental build plan for AegisOps AI.
                  </p>
                </div>
                <a
                  href={apiDocsUrl}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-2 rounded-lg border border-blue-500/30 bg-blue-600/15 px-4 py-2 text-xs font-medium text-blue-300 transition-colors hover:bg-blue-600/25"
                >
                  Open FastAPI Swagger Docs
                  <ExternalLink className="h-3.5 w-3.5" />
                </a>
              </div>

              <div className="space-y-3">
                {ROADMAP_PHASES.map((item) => (
                  <div
                    key={item.phase}
                    className="flex items-center justify-between rounded-xl border border-slate-800 bg-navy-800/80 p-4"
                  >
                    <div className="flex items-center gap-3">
                      <ShieldAlert className="h-4 w-4 text-blue-400" />
                      <div>
                        <p className="text-sm font-semibold text-slate-100">
                          {item.phase}: {item.title}
                        </p>
                      </div>
                    </div>
                    <StatusBadge
                      label={item.status}
                      variant={
                        item.status === "Completed"
                          ? "healthy"
                          : item.status === "Next"
                          ? "live"
                          : "demo"
                      }
                    />
                  </div>
                ))}
              </div>
            </div>
          )}
        </main>
      </div>
    </div>
  );
};
