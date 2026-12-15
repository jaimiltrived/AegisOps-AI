import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Activity, FolderPlus, Plus, Trash2 } from "lucide-react";
import { applicationsApi, projectsApi } from "../../api/endpoints";
import { StatusBadge } from "../StatusBadge";

export const ProjectsPanel: React.FC = () => {
  const qc = useQueryClient();
  const [selectedProjectId, setSelectedProjectId] = useState<string | null>(null);

  const [projName, setProjName] = useState("");
  const [projDesc, setProjDesc] = useState("");

  const [appName, setAppName] = useState("");
  const [appEnv, setAppEnv] = useState<"production" | "staging" | "development">("production");
  const [appUrl, setAppUrl] = useState("");

  const projectsQuery = useQuery({
    queryKey: ["projects"],
    queryFn: projectsApi.list,
  });

  const activeProjectId =
    selectedProjectId || projectsQuery.data?.[0]?.id || undefined;

  const appsQuery = useQuery({
    queryKey: ["applications", activeProjectId],
    queryFn: () => applicationsApi.list(activeProjectId),
    enabled: Boolean(activeProjectId),
  });

  const createProjectMut = useMutation({
    mutationFn: projectsApi.create,
    onSuccess: (created) => {
      setProjName("");
      setProjDesc("");
      setSelectedProjectId(created.id);
      qc.invalidateQueries({ queryKey: ["projects"] });
      qc.invalidateQueries({ queryKey: ["monitoring-overview"] });
    },
  });

  const deleteProjectMut = useMutation({
    mutationFn: projectsApi.remove,
    onSuccess: () => {
      setSelectedProjectId(null);
      qc.invalidateQueries({ queryKey: ["projects"] });
      qc.invalidateQueries({ queryKey: ["monitoring-overview"] });
    },
  });

  const createAppMut = useMutation({
    mutationFn: applicationsApi.create,
    onSuccess: () => {
      setAppName("");
      setAppUrl("");
      qc.invalidateQueries({ queryKey: ["applications", activeProjectId] });
      qc.invalidateQueries({ queryKey: ["monitoring-overview"] });
    },
  });

  const checkAppMut = useMutation({
    mutationFn: applicationsApi.checkNow,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["applications", activeProjectId] });
      qc.invalidateQueries({ queryKey: ["monitoring-overview"] });
      qc.invalidateQueries({ queryKey: ["monitoring-metrics"] });
      qc.invalidateQueries({ queryKey: ["monitoring-alerts"] });
    },
  });

  const deleteAppMut = useMutation({
    mutationFn: applicationsApi.remove,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["applications", activeProjectId] });
      qc.invalidateQueries({ queryKey: ["monitoring-overview"] });
    },
  });

  const handleCreateProject = (e: React.FormEvent) => {
    e.preventDefault();
    if (!projName.trim()) return;
    createProjectMut.mutate({ name: projName.trim(), description: projDesc.trim() || undefined });
  };

  const handleCreateApp = (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeProjectId || !appName.trim()) return;
    createAppMut.mutate({
      project_id: activeProjectId,
      name: appName.trim(),
      environment: appEnv,
      health_check_url: appUrl.trim() || undefined,
    });
  };

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-100">Projects &amp; Applications</h1>
        <p className="text-sm text-slate-400">
          Create projects, register monitored applications, and run live HTTP health checks.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="space-y-4 rounded-xl border border-slate-800 bg-navy-800/80 p-5">
          <h2 className="flex items-center gap-2 text-base font-semibold text-slate-100">
            <FolderPlus className="h-4 w-4 text-blue-400" />
            Projects
          </h2>

          <form onSubmit={handleCreateProject} className="space-y-2.5">
            <input
              type="text"
              required
              placeholder="Project name (e.g. Core Payments)"
              value={projName}
              onChange={(e) => setProjName(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100 placeholder-slate-500 focus:border-blue-500 focus:outline-none"
            />
            <input
              type="text"
              placeholder="Description (optional)"
              value={projDesc}
              onChange={(e) => setProjDesc(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100 placeholder-slate-500 focus:border-blue-500 focus:outline-none"
            />
            <button
              type="submit"
              disabled={createProjectMut.isPending}
              className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-blue-600 px-3 py-2 text-xs font-semibold text-white hover:bg-blue-500 disabled:opacity-50"
            >
              <Plus className="h-3.5 w-3.5" />
              Create Project
            </button>
          </form>

          <div className="space-y-2 pt-2">
            {(projectsQuery.data || []).map((proj) => {
              const selected = proj.id === activeProjectId;
              return (
                <div
                  key={proj.id}
                  className={`flex items-center justify-between rounded-lg border p-3 transition-colors ${
                    selected
                      ? "border-blue-500/40 bg-blue-600/10"
                      : "border-slate-800 bg-navy-900/60 hover:border-slate-700"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => setSelectedProjectId(proj.id)}
                    className="flex-1 text-left"
                  >
                    <p className="text-sm font-medium text-slate-100">{proj.name}</p>
                    {proj.description && (
                      <p className="mt-0.5 text-xs text-slate-400">{proj.description}</p>
                    )}
                  </button>
                  <button
                    type="button"
                    aria-label={`Delete ${proj.name}`}
                    onClick={() => deleteProjectMut.mutate(proj.id)}
                    className="ml-2 rounded p-1.5 text-slate-400 hover:bg-rose-500/10 hover:text-rose-400"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              );
            })}
            {projectsQuery.data?.length === 0 && (
              <p className="text-xs text-slate-500">No projects yet. Create one above.</p>
            )}
          </div>
        </div>

        <div className="space-y-4 rounded-xl border border-slate-800 bg-navy-800/80 p-5 lg:col-span-2">
          <h2 className="text-base font-semibold text-slate-100">
            Registered Applications
          </h2>

          {!activeProjectId ? (
            <p className="text-xs text-slate-400">
              Select or create a project on the left to register applications.
            </p>
          ) : (
            <>
              <form onSubmit={handleCreateApp} className="grid grid-cols-1 gap-2.5 sm:grid-cols-4">
                <input
                  type="text"
                  required
                  placeholder="App name (e.g. auth-api)"
                  value={appName}
                  onChange={(e) => setAppName(e.target.value)}
                  className="rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100 placeholder-slate-500 focus:border-blue-500 focus:outline-none"
                />
                <select
                  value={appEnv}
                  onChange={(e) => setAppEnv(e.target.value as any)}
                  className="rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100 focus:border-blue-500 focus:outline-none"
                >
                  <option value="production">production</option>
                  <option value="staging">staging</option>
                  <option value="development">development</option>
                </select>
                <input
                  type="url"
                  placeholder="http://localhost:8000/api/v1/health"
                  value={appUrl}
                  onChange={(e) => setAppUrl(e.target.value)}
                  className="rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100 placeholder-slate-500 focus:border-blue-500 focus:outline-none"
                />
                <button
                  type="submit"
                  disabled={createAppMut.isPending}
                  className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-blue-600 px-3 py-2 text-xs font-semibold text-white hover:bg-blue-500 disabled:opacity-50"
                >
                  <Plus className="h-3.5 w-3.5" />
                  Register App
                </button>
              </form>

              <div className="space-y-3 pt-2">
                {(appsQuery.data || []).map((app) => (
                  <div
                    key={app.id}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-800 bg-navy-900/70 p-4"
                  >
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-semibold text-slate-100">{app.name}</span>
                        <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] text-slate-300">
                          {app.environment}
                        </span>
                        <StatusBadge
                          label={app.status.toUpperCase()}
                          variant={
                            app.status === "healthy"
                              ? "healthy"
                              : app.status === "unhealthy"
                              ? "critical"
                              : "degraded"
                          }
                        />
                      </div>
                      <p className="mt-1 text-xs text-slate-400">
                        {app.health_check_url || "No health-check URL configured"}
                        {app.last_response_time_ms !== null &&
                          ` • ${app.last_response_time_ms} ms`}
                        {app.last_http_status !== null && ` • HTTP ${app.last_http_status}`}
                      </p>
                    </div>

                    <div className="flex items-center gap-2">
                      {app.health_check_url && (
                        <button
                          type="button"
                          onClick={() => checkAppMut.mutate(app.id)}
                          disabled={checkAppMut.isPending}
                          className="inline-flex items-center gap-1.5 rounded-lg border border-blue-500/30 bg-blue-600/15 px-3 py-1.5 text-xs font-medium text-blue-300 hover:bg-blue-600/25 disabled:opacity-50"
                        >
                          <Activity className="h-3.5 w-3.5" />
                          Check Now
                        </button>
                      )}
                      <button
                        type="button"
                        aria-label={`Delete ${app.name}`}
                        onClick={() => deleteAppMut.mutate(app.id)}
                        className="rounded-lg border border-slate-700 p-1.5 text-slate-400 hover:border-rose-500/40 hover:text-rose-400"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                ))}
                {appsQuery.data?.length === 0 && (
                  <p className="text-xs text-slate-500">
                    No applications registered in this project yet.
                  </p>
                )}
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
