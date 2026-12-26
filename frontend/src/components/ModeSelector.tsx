import React from "react";
import {
  Activity,
  BrainCircuit,
  LayoutDashboard,
  Lock,
  Network,
  Rocket,
  Wrench,
} from "lucide-react";

export type SystemMode =
  | "overview"
  | "monitor"
  | "ai"
  | "recovery"
  | "delivery"
  | "security"
  | "infrastructure";

interface ModeSelectorProps {
  activeMode: SystemMode;
  onSelectMode: (mode: SystemMode) => void;
}

const MODES: {
  id: SystemMode;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  gradient: string;
}[] = [
  {
    id: "overview",
    label: "Overview",
    icon: LayoutDashboard,
    gradient: "from-blue-600/25 to-indigo-600/25 border-blue-500/40 text-blue-200",
  },
  {
    id: "monitor",
    label: "Monitor",
    icon: Activity,
    gradient: "from-cyan-600/25 to-blue-600/25 border-cyan-500/40 text-cyan-200",
  },
  {
    id: "ai",
    label: "AI Intelligence",
    icon: BrainCircuit,
    gradient: "from-violet-600/25 to-cyan-500/25 border-violet-500/40 text-violet-200",
  },
  {
    id: "recovery",
    label: "Recovery",
    icon: Wrench,
    gradient: "from-emerald-600/25 to-teal-500/25 border-emerald-500/40 text-emerald-200",
  },
  {
    id: "delivery",
    label: "Delivery",
    icon: Rocket,
    gradient: "from-indigo-600/25 to-violet-500/25 border-indigo-500/40 text-indigo-200",
  },
  {
    id: "security",
    label: "Security",
    icon: Lock,
    gradient: "from-amber-600/25 to-orange-500/25 border-amber-500/40 text-amber-200",
  },
  {
    id: "infrastructure",
    label: "Infrastructure",
    icon: Network,
    gradient: "from-blue-600/25 to-cyan-500/25 border-cyan-500/40 text-cyan-200",
  },
];

export const ModeSelector: React.FC<ModeSelectorProps> = ({
  activeMode,
  onSelectMode,
}) => {
  return (
    <div
      role="tablist"
      aria-label="AegisOps operating modes"
      className="flex items-center gap-1.5 overflow-x-auto border-b border-slate-800/80 bg-navy-900/70 px-4 py-2 lg:px-6"
    >
      <span className="mr-1 hidden text-[10px] font-semibold uppercase tracking-wider text-slate-500 xl:inline">
        Mode:
      </span>
      {MODES.map((m) => {
        const Icon = m.icon;
        const active = activeMode === m.id;
        return (
          <button
            key={m.id}
            role="tab"
            aria-selected={active}
            type="button"
            onClick={() => onSelectMode(m.id)}
            className={`inline-flex shrink-0 items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs font-medium transition-all ${
              active
                ? `bg-gradient-to-r ${m.gradient} shadow-sm`
                : "border-transparent text-slate-400 hover:bg-navy-800 hover:text-slate-200"
            }`}
          >
            <Icon className="h-3.5 w-3.5" />
            {m.label}
          </button>
        );
      })}
    </div>
  );
};
