import React from "react";
import { ExternalLink, Shield, ShieldAlert } from "lucide-react";
import type { User } from "../../types";
import { StatusBadge } from "../StatusBadge";
import { PageHeader } from "../ui/PageHeader";

const ROADMAP_PHASES = [
  { phase: "v0.1.0", title: "Foundation, Auth & RBAC", status: "Completed" },
  { phase: "v0.2.0", title: "Docker, Prometheus & Alerting", status: "Completed" },
  { phase: "v0.3.0", title: "Incident Management & Loki Logs", status: "Completed" },
  { phase: "v0.4.0", title: "AI Root Cause Analysis (Ollama)", status: "Completed" },
  { phase: "v0.5.0", title: "Controlled Self-Healing Engine", status: "Completed" },
  { phase: "v0.6.0", title: "CI/CD Deployments & Trivy DevSecOps", status: "Completed" },
  { phase: "v0.7.0", title: "Infrastructure Intelligence & SRE Reports", status: "Completed" },
  { phase: "v0.9.7", title: "Live Docker Compose, Ollama & kind K8s Verification", status: "Completed" },
];

export const SettingsPanel: React.FC<{ user: User }> = ({ user }) => {
  const apiDocsUrl = (
    import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1"
  ).replace(/\/api\/v1\/?$/, "/docs");

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <PageHeader
        title="Workspace & Account Settings"
        description="Inspect your authenticated identity, RBAC permissions, and API documentation."
        actions={
          <a
            href={apiDocsUrl}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-2 rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-4 py-2 text-xs font-medium text-cyan-300 hover:bg-cyan-500/20"
          >
            Open Swagger API Docs
            <ExternalLink className="h-3.5 w-3.5" />
          </a>
        }
      />

      <div className="rounded-xl border border-slate-800 bg-navy-800/80 p-6">
        <h2 className="mb-4 flex items-center gap-2 text-base font-semibold text-slate-100">
          <Shield className="h-4 w-4 text-cyan-400" />
          Profile &amp; Role-Based Access Control
        </h2>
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
        </dl>
      </div>

      <div className="rounded-xl border border-slate-800 bg-navy-800/80 p-6 space-y-3">
        <h2 className="text-base font-semibold text-slate-100">Platform Milestones</h2>
        <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
          {ROADMAP_PHASES.map((item) => (
            <div
              key={item.phase}
              className="flex items-center justify-between rounded-lg border border-slate-800 bg-navy-900/70 p-3"
            >
              <div className="flex items-center gap-2.5">
                <ShieldAlert className="h-4 w-4 text-cyan-400" />
                <div>
                  <p className="text-xs font-semibold text-slate-100">{item.phase}</p>
                  <p className="text-[11px] text-slate-400">{item.title}</p>
                </div>
              </div>
              <StatusBadge label={item.status} variant="healthy" />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
