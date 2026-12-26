import React from "react";
import { LucideIcon } from "lucide-react";
import { SystemStatusIndicator } from "../ui/SystemStatusIndicator";

export interface ServiceNodeData {
  id: string;
  name: string;
  layer: string;
  status: "healthy" | "degraded" | "unavailable" | "critical";
  statusText: string;
  endpointOrTarget: string;
  details: string;
  icon: LucideIcon;
}

interface ServiceNodeProps {
  node: ServiceNodeData;
  selected: boolean;
  onSelect: (node: ServiceNodeData) => void;
}

export const ServiceNode: React.FC<ServiceNodeProps> = ({
  node,
  selected,
  onSelect,
}) => {
  const Icon = node.icon;
  return (
    <button
      type="button"
      onClick={() => onSelect(node)}
      className={`w-full rounded-xl border p-4 text-left transition-all ${
        selected
          ? "border-cyan-400/60 bg-gradient-to-br from-blue-600/15 to-violet-600/15 shadow-lg"
          : "border-slate-800 bg-navy-900/80 hover:border-slate-700 hover:bg-navy-800/80"
      }`}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <div className="rounded-lg border border-slate-700 bg-navy-950 p-2 text-cyan-400">
            <Icon className="h-4 w-4" />
          </div>
          <div>
            <p className="text-sm font-semibold text-slate-100">{node.name}</p>
            <p className="text-[11px] text-slate-400">{node.layer}</p>
          </div>
        </div>
        <SystemStatusIndicator status={node.status} label={node.statusText} />
      </div>
      <p className="mt-2.5 truncate font-mono text-[11px] text-slate-400">
        {node.endpointOrTarget}
      </p>
    </button>
  );
};
