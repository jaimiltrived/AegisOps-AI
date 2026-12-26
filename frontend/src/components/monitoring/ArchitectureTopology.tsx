import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  Box,
  BrainCircuit,
  Container,
  Database,
  FileText,
  Globe,
  Lock,
  Maximize2,
  Rocket,
  Server,
  ZoomIn,
  ZoomOut,
} from "lucide-react";
import {
  deploymentsApi,
  incidentsApi,
  k8sApi,
  monitoringApi,
  securityApi,
  systemApi,
} from "../../api/endpoints";
import { GradientCard } from "../ui/GradientCard";
import { PageHeader } from "../ui/PageHeader";
import { StatusBadge } from "../StatusBadge";
import { SystemStatusIndicator } from "../ui/SystemStatusIndicator";
import { type ServiceNodeData } from "./ServiceNode";

interface PositionedNode extends ServiceNodeData {
  x: number;
  y: number;
}

interface EdgeDef {
  from: string;
  to: string;
}

const EDGES: EdgeDef[] = [
  { from: "frontend", to: "backend" },
  { from: "backend", to: "postgres" },
  { from: "backend", to: "docker" },
  { from: "backend", to: "prometheus" },
  { from: "backend", to: "loki" },
  { from: "backend", to: "ollama" },
  { from: "backend", to: "kubernetes" },
  { from: "cicd", to: "backend" },
  { from: "cicd", to: "trivy" },
];

export const ArchitectureTopology: React.FC = () => {
  const [selectedId, setSelectedId] = useState<string>("backend");
  const [zoom, setZoom] = useState<number>(1);

  const healthQuery = useQuery({ queryKey: ["system-health"], queryFn: systemApi.health });
  const overviewQuery = useQuery({ queryKey: ["monitoring-overview"], queryFn: monitoringApi.overview });
  const k8sQuery = useQuery({ queryKey: ["k8s-pods", "default"], queryFn: () => k8sApi.pods("default") });
  const deploymentsQuery = useQuery({ queryKey: ["deployments"], queryFn: deploymentsApi.list });
  const scansQuery = useQuery({ queryKey: ["security-scans"], queryFn: securityApi.scans });
  const incidentsQuery = useQuery({ queryKey: ["incidents"], queryFn: () => incidentsApi.list() });

  const health = healthQuery.data;
  const ov = overviewQuery.data;
  const k8s = k8sQuery.data;
  const openIncidents = (incidentsQuery.data || []).filter(
    (i) => i.status !== "Resolved" && i.status !== "Closed"
  );

  const nodes: PositionedNode[] = [
    {
      id: "frontend",
      name: "React + Vite UI",
      layer: "Presentation",
      status: "healthy",
      statusText: "LIVE",
      endpointOrTarget: window.location.origin,
      details: "TypeScript + Tailwind CSS SRE Command Center communicating via /api/v1.",
      icon: Globe,
      x: 340,
      y: 35,
    },
    {
      id: "cicd",
      name: "CI/CD Pipelines",
      layer: "GitHub Actions",
      status: "healthy",
      statusText: `${deploymentsQuery.data?.length ?? 0} DEPLOYS`,
      endpointOrTarget: "/deployments/webhooks/github",
      details: "HMAC-SHA256 verified GitHub webhook + post-deployment health verification.",
      icon: Rocket,
      x: 70,
      y: 120,
    },
    {
      id: "trivy",
      name: "Trivy Scanner",
      layer: "DevSecOps",
      status: "healthy",
      statusText: `${scansQuery.data?.length ?? 0} SCANS`,
      endpointOrTarget: "trivy v0.58.2",
      details: "Scans container images and dependencies; stores CVEs with severity breakdown.",
      icon: Lock,
      x: 70,
      y: 265,
    },
    {
      id: "backend",
      name: "FastAPI Control Plane",
      layer: "API & Orchestration",
      status: health?.status === "healthy" ? "healthy" : "degraded",
      statusText: health ? health.status.toUpperCase() : "CHECKING",
      endpointOrTarget: "/api/v1/health",
      details: `Service: ${health?.service || "AegisOps AI"} v${health?.version || "0.1.0"} (${health?.environment || "unknown"})`,
      icon: Server,
      x: 340,
      y: 175,
    },
    {
      id: "postgres",
      name: "PostgreSQL Database",
      layer: "Persistence",
      status: health?.database === "healthy" ? "healthy" : "unavailable",
      statusText: health?.database === "healthy" ? "CONNECTED" : "UNAVAILABLE",
      endpointOrTarget: "Alembic 0001–0008",
      details: `Health check status: ${health?.database || "unknown"}. Stores users, projects, incidents, analyses, and audit logs.`,
      icon: Database,
      x: 340,
      y: 335,
    },
    {
      id: "docker",
      name: "Docker Socket Proxy",
      layer: "Container Runtime",
      status: ov?.docker_available ? "healthy" : "unavailable",
      statusText: ov?.docker_available ? "CONNECTED" : "UNAVAILABLE",
      endpointOrTarget: `${ov?.container_count ?? 0} containers`,
      details: ov?.docker_available
        ? `Restricted proxy active; ${ov.container_count} containers monitored.`
        : ov?.docker_error || "Docker daemon not reachable.",
      icon: Container,
      x: 615,
      y: 45,
    },
    {
      id: "prometheus",
      name: "Prometheus",
      layer: "Metrics",
      status: ov?.prometheus_available ? "healthy" : "unavailable",
      statusText: ov?.prometheus_available ? "CONNECTED" : "UNAVAILABLE",
      endpointOrTarget: "prometheus:9090",
      details: ov?.prometheus_available
        ? "Prometheus HTTP API reachable for CPU, memory, and target availability queries."
        : ov?.prometheus_error || "Prometheus endpoint not reachable.",
      icon: Activity,
      x: 615,
      y: 140,
    },
    {
      id: "loki",
      name: "Grafana Loki",
      layer: "Logs",
      status: "healthy",
      statusText: "CONFIGURED",
      endpointOrTarget: "loki:3100",
      details: "LogQL integration used by Incident Investigation to correlate application logs.",
      icon: FileText,
      x: 615,
      y: 235,
    },
    {
      id: "ollama",
      name: "Ollama AI Engine",
      layer: "Local LLM",
      status: "healthy",
      statusText: "llama3.2:3b",
      endpointOrTarget: "11434/api/generate",
      details: "Evidence-grounded Root Cause Analysis. Invoked on-demand from AI Investigation.",
      icon: BrainCircuit,
      x: 615,
      y: 330,
    },
    {
      id: "kubernetes",
      name: "Kubernetes Cluster",
      layer: "Orchestration",
      status: k8s?.available ? "healthy" : "unavailable",
      statusText: k8s?.available ? "CONNECTED" : "UNAVAILABLE",
      endpointOrTarget: k8s ? `${k8s.namespace} (${k8s.pods.length} pods)` : "Checking...",
      details: k8s?.available
        ? `${k8s.pods.length} pods monitored in namespace '${k8s.namespace}'.`
        : k8s?.error || "No kubeconfig / cluster unreachable.",
      icon: Box,
      x: 615,
      y: 425,
    },
  ];

  const nodeMap = Object.fromEntries(nodes.map((n) => [n.id, n]));
  const selectedNode = nodeMap[selectedId] || nodeMap["backend"];

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <PageHeader
        title="System Architecture & Service Topology"
        description="Interactive dependency graph of AegisOps AI services, data stores, and live infrastructure integrations. Click any node to inspect status and blast radius."
        badge={<StatusBadge label="LIVE TOPOLOGY" variant="live" />}
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div
          className="relative overflow-hidden rounded-2xl border border-slate-800 bg-navy-950 p-4 lg:col-span-2"
          style={{
            backgroundImage: "radial-gradient(rgba(148, 163, 184, 0.14) 1px, transparent 1px)",
            backgroundSize: "20px 20px",
          }}
        >
          <div className="mb-3 flex items-center justify-between">
            <div className="flex items-center gap-3 text-[11px] text-slate-400">
              <span className="inline-flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full bg-cyan-400" /> Active Dependency
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full bg-rose-400" /> Degraded / Critical Path
              </span>
            </div>
            <div className="flex items-center gap-1 rounded-lg border border-slate-800 bg-navy-900/90 p-1">
              <button
                type="button"
                aria-label="Zoom out"
                onClick={() => setZoom((z) => Math.max(0.8, Number((z - 0.1).toFixed(2))))}
                className="rounded p-1 text-slate-300 hover:bg-navy-800"
              >
                <ZoomOut className="h-3.5 w-3.5" />
              </button>
              <span className="px-1.5 font-mono text-[11px] text-slate-300">
                {Math.round(zoom * 100)}%
              </span>
              <button
                type="button"
                aria-label="Zoom in"
                onClick={() => setZoom((z) => Math.min(1.2, Number((z + 0.1).toFixed(2))))}
                className="rounded p-1 text-slate-300 hover:bg-navy-800"
              >
                <ZoomIn className="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                aria-label="Reset zoom"
                onClick={() => setZoom(1)}
                className="rounded p-1 text-slate-300 hover:bg-navy-800"
              >
                <Maximize2 className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>

          <div className="overflow-auto">
            <div
              className="relative h-[510px] w-[830px] origin-top-left transition-transform duration-150"
              style={{ transform: `scale(${zoom})` }}
            >
              <svg
                className="pointer-events-none absolute inset-0 h-full w-full"
                viewBox="0 0 830 510"
              >
                {EDGES.map((edge) => {
                  const src = nodeMap[edge.from];
                  const dst = nodeMap[edge.to];
                  if (!src || !dst) return null;
                  const x1 = src.x + 95;
                  const y1 = src.y + 34;
                  const x2 = dst.x + 95;
                  const y2 = dst.y + 34;
                  const cx1 = (x1 + x2) / 2;
                  const isAlert =
                    src.status !== "healthy" ||
                    dst.status !== "healthy" ||
                    (openIncidents.length > 0 && edge.to === "backend");
                  return (
                    <path
                      key={`${edge.from}-${edge.to}`}
                      d={`M ${x1} ${y1} C ${cx1} ${y1}, ${cx1} ${y2}, ${x2} ${y2}`}
                      fill="none"
                      stroke={isAlert ? "#F87171" : "#38BDF8"}
                      strokeOpacity={isAlert ? 0.75 : 0.45}
                      strokeWidth={isAlert ? 2.2 : 1.6}
                      strokeDasharray={isAlert ? "5 4" : undefined}
                    />
                  );
                })}
              </svg>

              {nodes.map((node) => {
                const Icon = node.icon;
                const isSelected = node.id === selectedNode.id;
                const isWarn = node.status !== "healthy";
                return (
                  <button
                    key={node.id}
                    type="button"
                    onClick={() => setSelectedId(node.id)}
                    style={{ left: `${node.x}px`, top: `${node.y}px` }}
                    className={`absolute w-[195px] rounded-xl border p-3 text-left transition-all ${
                      isSelected
                        ? "border-cyan-400 bg-navy-800 shadow-lg shadow-cyan-500/15"
                        : isWarn
                        ? "border-amber-500/40 bg-navy-900/95 hover:border-amber-400"
                        : "border-slate-700/80 bg-navy-900/95 hover:border-blue-500/50"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-1.5">
                      <div className="flex items-center gap-2 truncate">
                        <Icon className="h-4 w-4 shrink-0 text-cyan-400" />
                        <span className="truncate text-xs font-semibold text-slate-100">
                          {node.name}
                        </span>
                      </div>
                    </div>
                    <div className="mt-1.5 flex items-center justify-between gap-1">
                      <span className="text-[10px] text-slate-400">{node.layer}</span>
                      <SystemStatusIndicator status={node.status} label={node.statusText} />
                    </div>
                  </button>
                );
              })}
            </div>
          </div>
        </div>

        <div className="space-y-4">
          <GradientCard accent={selectedNode.status === "unavailable" ? "warning" : "ai"}>
            <p className="text-[11px] font-semibold uppercase tracking-wider text-cyan-300">
              Component Inspector
            </p>
            <h2 className="mt-1 text-lg font-bold text-slate-100">{selectedNode.name}</h2>
            <p className="text-xs text-slate-400">{selectedNode.layer}</p>

            <div className="mt-4 space-y-2.5 text-xs">
              <div>
                <span className="text-slate-400">Status: </span>
                <span className="font-semibold text-slate-100">{selectedNode.statusText}</span>
              </div>
              <div>
                <span className="text-slate-400">Endpoint / Target: </span>
                <span className="font-mono text-cyan-300">{selectedNode.endpointOrTarget}</span>
              </div>
              <p className="rounded-lg border border-slate-800 bg-navy-950/70 p-3 leading-relaxed text-slate-300">
                {selectedNode.details}
              </p>
              {health?.timestamp && (
                <p className="text-[11px] text-slate-500">
                  Last backend probe: {new Date(health.timestamp).toLocaleString()}
                </p>
              )}
            </div>
          </GradientCard>

          <div className="rounded-xl border border-slate-800 bg-navy-800/80 p-4 space-y-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Blast Radius &amp; Active Incidents ({openIncidents.length})
            </h3>
            {openIncidents.slice(0, 3).map((inc) => (
              <div key={inc.id} className="rounded border border-rose-500/30 bg-rose-500/10 p-2.5 text-xs">
                <p className="font-medium text-slate-100">{inc.title}</p>
                <p className="text-[11px] text-rose-300">
                  {inc.severity} • {inc.status}
                </p>
              </div>
            ))}
            {openIncidents.length === 0 && (
              <p className="text-xs text-slate-500">No open incidents affecting topology.</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
