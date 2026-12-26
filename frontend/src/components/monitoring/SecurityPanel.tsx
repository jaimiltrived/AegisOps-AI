import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ShieldAlert, ShieldCheck } from "lucide-react";
import { projectsApi, securityApi } from "../../api/endpoints";
import { StatusBadge } from "../StatusBadge";

export const SecurityPanel: React.FC = () => {
  const qc = useQueryClient();
  const [projectId, setProjectId] = useState("");
  const [target, setTarget] = useState("aegisops-backend:latest");
  const [scanType, setScanType] = useState("container_image");

  const projectsQuery = useQuery({ queryKey: ["projects"], queryFn: projectsApi.list });
  const activeProjId = projectId || projectsQuery.data?.[0]?.id || "";

  const scansQuery = useQuery({ queryKey: ["security-scans"], queryFn: securityApi.scans });

  const scanMut = useMutation({
    mutationFn: securityApi.runScan,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["security-scans"] });
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeProjId || !target.trim()) return;
    scanMut.mutate({
      project_id: activeProjId,
      target: target.trim(),
      scan_type: scanType,
    });
  };

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-100">DevSecOps &amp; Trivy Scanning</h1>
        <p className="text-sm text-slate-400">
          Scan container images and dependencies with Trivy. Detected CVEs are distinguished from confirmed exploitable incidents.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="space-y-3 rounded-xl border border-slate-800 bg-navy-800/80 p-5">
          <h2 className="flex items-center gap-2 text-base font-semibold text-slate-100">
            <ShieldCheck className="h-4 w-4 text-emerald-400" />
            Run Trivy Scan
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
              value={scanType}
              onChange={(e) => setScanType(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100"
            >
              <option value="container_image">Container Image</option>
              <option value="dependency">Dependency / Filesystem</option>
              <option value="iac">IaC / Config</option>
            </select>
            <input
              type="text"
              required
              placeholder="Image or path (e.g. nginx:alpine)"
              value={target}
              onChange={(e) => setTarget(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-100"
            />
            <button
              type="submit"
              disabled={!activeProjId || scanMut.isPending}
              className="w-full rounded-lg bg-blue-600 px-3 py-2 text-xs font-semibold text-white hover:bg-blue-500 disabled:opacity-50"
            >
              {scanMut.isPending ? "Scanning..." : "Run Trivy Scan"}
            </button>
          </form>
        </div>

        <div className="space-y-3 rounded-xl border border-slate-800 bg-navy-800/80 p-5 lg:col-span-2">
          <h2 className="flex items-center gap-2 text-base font-semibold text-slate-100">
            <ShieldAlert className="h-4 w-4 text-amber-400" />
            Security Scan History
          </h2>

          {(scansQuery.data || []).map((scan) => (
            <div
              key={scan.id}
              className="rounded-lg border border-slate-800 bg-navy-900/70 p-4 space-y-2"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <p className="text-sm font-semibold text-slate-100">
                    {scan.target} <span className="text-xs text-slate-400">({scan.scan_type})</span>
                  </p>
                  <p className="text-xs text-slate-400">
                    Critical: {scan.critical_count} • High: {scan.high_count} • Medium:{" "}
                    {scan.medium_count} • Low: {scan.low_count}
                  </p>
                </div>
                <StatusBadge
                  label={scan.status.toUpperCase()}
                  variant={
                    scan.status === "completed"
                      ? scan.critical_count > 0
                        ? "critical"
                        : "healthy"
                      : "degraded"
                  }
                />
              </div>
              {scan.error_message && (
                <p className="text-xs text-amber-300">{scan.error_message}</p>
              )}
              {scan.vulnerabilities.slice(0, 5).map((v) => (
                <div
                  key={v.id}
                  className="flex items-center justify-between rounded bg-navy-950 px-3 py-1.5 text-xs"
                >
                  <span className="font-mono text-slate-200">
                    {v.vulnerability_id} ({v.package_name} {v.installed_version})
                  </span>
                  <span className="text-slate-400">
                    {v.severity} {v.fixed_version ? `→ fix: ${v.fixed_version}` : ""}
                  </span>
                </div>
              ))}
            </div>
          ))}
          {scansQuery.data?.length === 0 && (
            <p className="text-xs text-slate-500">No security scans recorded yet.</p>
          )}
        </div>
      </div>
    </div>
  );
};
