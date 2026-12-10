import React from "react";
import {
  Activity,
  BellRing,
  BookOpen,
  Container,
  FolderKanban,
  LayoutDashboard,
  ShieldCheck,
  UserCheck,
} from "lucide-react";

export type DashboardTab =
  | "overview"
  | "projects"
  | "containers"
  | "alerts"
  | "account"
  | "roadmap";

interface SidebarProps {
  activeTab: DashboardTab;
  onSelectTab: (tab: DashboardTab) => void;
}

const NAV_ITEMS: {
  id: DashboardTab;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
}[] = [
  { id: "overview", label: "Infrastructure Overview", icon: LayoutDashboard },
  { id: "projects", label: "Projects & Apps", icon: FolderKanban },
  { id: "containers", label: "Docker Containers", icon: Container },
  { id: "alerts", label: "Alerts & Rules", icon: BellRing },
  { id: "account", label: "Identity & RBAC", icon: UserCheck },
  { id: "roadmap", label: "Roadmap & API Docs", icon: BookOpen },
];

export const Sidebar: React.FC<SidebarProps> = ({ activeTab, onSelectTab }) => {
  return (
    <aside className="flex w-64 shrink-0 flex-col border-r border-slate-800 bg-navy-900">
      <div className="flex h-16 items-center gap-3 border-b border-slate-800 px-5">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-blue-500/30 bg-blue-600/20 text-blue-400">
          <ShieldCheck className="h-5 w-5" />
        </div>
        <div>
          <span className="block text-sm font-bold tracking-tight text-slate-100">
            AegisOps AI
          </span>
          <span className="block text-[11px] text-slate-400">
            Detect. Understand. Recover.
          </span>
        </div>
      </div>

      <nav className="flex-1 space-y-1 p-3">
        <p className="px-3 pb-1.5 pt-2 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
          Monitoring Plane
        </p>
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => onSelectTab(item.id)}
              className={`flex w-full items-center gap-3 rounded-lg border px-3 py-2.5 text-sm font-medium transition-colors ${
                isActive
                  ? "border-blue-500/30 bg-blue-600/15 text-blue-400"
                  : "border-transparent text-slate-400 hover:bg-navy-800 hover:text-slate-200"
              }`}
            >
              <Icon className="h-4 w-4" />
              {item.label}
            </button>
          );
        })}
      </nav>

      <div className="border-t border-slate-800 p-4">
        <div className="rounded-lg border border-slate-800 bg-navy-950/70 p-3">
          <div className="flex items-center gap-2 text-xs font-medium text-slate-300">
            <Activity className="h-3.5 w-3.5 text-emerald-400" />
            Phase 2 — v0.2.0
          </div>
          <p className="mt-1 text-[11px] leading-relaxed text-slate-500">
            Projects, Applications, Docker, Prometheus &amp; Alerting active.
          </p>
        </div>
      </div>
    </aside>
  );
};
