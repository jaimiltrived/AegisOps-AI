import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { GitBranch, Plus, Rocket } from "lucide-react";
import { applicationsApi, deploymentsApi, projectsApi } from "../../api/endpoints";
import { StatusBadge } from "../StatusBadge";

export const DeploymentsPanel: React.FC = () => {
  const qc = useQueryClient();
  const [projectId, setProjectId] = useState("");
  const [appId, setAppId] = useState("");
  const [repo, setRepo] = useState("jaimiltrived/AegisOps-AI");
  const [branch, setBranch] = useState("main");
  const [commitSha, setCommitSha] = useState("");
  const [imageTag, setImageTag] = useState("v0.6.0");
  const [environment, setEnvironment] = useState("production");
  const [buildStatus, setBuildStatus] = useState("success");
  const [deploymentStatus, setDeploymentStatus] = useState("deployed");

  const projectsQuery = useQuery({ queryKey: ["projects"], queryFn: projectsApi.list });
  const activeProjId = projectId || projectsQuery.data?.[0]?.id || "";
  const appsQuery = useQuery({
    queryKey: ["applications", activeProjId],
    queryFn: () => applicationsApi.list(activeProjId),
    enabled: Boolean(activeProjId),
  });
  const deploymentsQuery = useQuery({ queryKey: ["deployments"], queryFn: deploymentsApi.list });

  const createMut = useMutation({
    mutationFn: deploymentsApi.create,
    onSuccess: () => {
      setCommitSha("");
      qc.invalidateQueries({ queryKey: ["deployments"] });
      qc.invalidateQueries({ queryKey: ["incidents"] });
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeProjId || !commitSha.trim()) return;
    createMut.mutate({
      project_id: activeProjId,
      application_id: appId || undefined,
      repository: repo.trim(),
      branch: branch.trim(),
      commit_sha: commitSha.trim(),
      image_tag: imageTag.trim(),
      environment,
      build_status: buildStatus,
      deployment_status: deploymentStatus,
    });
  };

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-100">CI/CD Deployment Center</h1>
        <p className="text-sm text-slate-400">
          Track GitHub Actions builds, deployments, and post-deployment health verification.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="space-y-3 rounded-xl border border-slate-800 bg-navy-800/80 p-5">
          <h2 className="flex items-center gap-2 text-base font-semibold text-slate-100">
            <Rocket className="h-4 w-4 text-blue-400" />
            Record Deployment
          </h2>
          <form onSubmit={handleSubmit} className="space-y-2.5">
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
              value={appId}
              onChange={(e) => setAppId(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100"
            >
              <option value="">Optional: Link application for health check</option>
              {(appsQuery.data || []).map((a) => (
                <option key={a.id} value={a.id}>{a.name}</option>
              ))}
            </select>
            <input
              type="text"
              required
              placeholder="Repository"
              value={repo}
              onChange={(e) => setRepo(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100"
            />
            <div className="grid grid-cols-2 gap-2">
              <input
                type="text"
                required
                placeholder="Branch"
                value={branch}
                onChange={(e) => setBranch(e.target.value)}
                className="rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100"
              />
              <input
                type="text"
                required
                minLength={6}
                placeholder="Commit SHA"
                value={commitSha}
                onChange={(e) => setCommitSha(e.target.value)}
                className="rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100"
              />
            </div>
            <div className="grid grid-cols-2 gap-2">
              <input
                type="text"
                required
                placeholder="Image tag"
                value={imageTag}
                onChange={(e) => setImageTag(e.target.value)}
                className="rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100"
              />
              <select
                value={environment}
                onChange={(e) => setEnvironment(e.target.value)}
                className="rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100"
              >
                <option value="production">production</option>
                <option value="staging">staging</option>
                <option value="development">development</option>
              </select>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <select
                value={buildStatus}
                onChange={(e) => setBuildStatus(e.target.value)}
                className="rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100"
              >
                <option value="success">Build: success</option>
                <option value="failed">Build: failed</option>
              </select>
              <select
                value={deploymentStatus}
                onChange={(e) => setDeploymentStatus(e.target.value)}
                className="rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100"
              >
                <option value="deployed">Deploy: deployed</option>
                <option value="failed">Deploy: failed</option>
              </select>
            </div>
            <button
              type="submit"
              disabled={!activeProjId || createMut.isPending}
              className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-blue-600 px-3 py-2 text-xs font-semibold text-white hover:bg-blue-500 disabled:opacity-50"
            >
              <Plus className="h-3.5 w-3.5" />
              Record &amp; Verify
            </button>
          </form>
        </div>

        <div className="space-y-3 rounded-xl border border-slate-800 bg-navy-800/80 p-5 lg:col-span-2">
          <h2 className="flex items-center gap-2 text-base font-semibold text-slate-100">
            <GitBranch className="h-4 w-4 text-violet-400" />
            Deployment History
          </h2>

          {(deploymentsQuery.data || []).map((dep) => (
            <div
              key={dep.id}
              className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-800 bg-navy-900/70 p-4"
            >
              <div>
                <p className="text-sm font-semibold text-slate-100">
                  {dep.repository} <span className="font-mono text-xs text-blue-300">@{dep.commit_sha.slice(0, 7)}</span>
                </p>
                <p className="mt-0.5 text-xs text-slate-400">
                  {dep.branch} • {dep.image_tag} • {dep.environment} •{" "}
                  {new Date(dep.deployed_at).toLocaleString()}
                </p>
              </div>
              <div className="flex items-center gap-2">
                <StatusBadge
                  label={`Deploy: ${dep.deployment_status}`}
                  variant={dep.deployment_status === "failed" ? "critical" : "healthy"}
                />
                <StatusBadge
                  label={dep.health_verified ? "HEALTH VERIFIED" : "UNVERIFIED"}
                  variant={dep.health_verified ? "healthy" : "degraded"}
                />
              </div>
            </div>
          ))}
          {deploymentsQuery.data?.length === 0 && (
            <p className="text-xs text-slate-500">No deployments recorded yet.</p>
          )}
        </div>
      </div>
    </div>
  );
};
