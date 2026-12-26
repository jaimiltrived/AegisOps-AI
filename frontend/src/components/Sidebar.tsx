import React from "react";
import {
  Activity,
  Bell,
  Box,
  BrainCircuit,
  ChevronLeft,
  ChevronRight,
  FolderKanban,
  LayoutDashboard,
  Lock,
  Network,
  Rocket,
  Settings,
  ShieldAlert,
  ShieldCheck,
  Wrench,
  X,
  Zap,
} from "lucide-react";

export type DashboardTab =
  | "overview"
  | "applications"
  | "monitoring"
  | "incidents"
  | "ai"
  | "automation"
  | "recovery"
  | "deployments"
  | "security"
  | "kubernetes"
  | "architecture"
  | "notifications"
  | "settings";

interface SidebarProps {
  activeTab: DashboardTab;
  onSelectTab: (tab: DashboardTab) => void;
  collapsed: boolean;
  onToggleCollapse: () => void;
  mobileOpen: boolean;
  onCloseMobile: () => void;
  unreadNotifications?: number;
}

const NAV_GROUPS: {
  group: string;
  items: {
    id: DashboardTab;
    label: string;
    icon: React.ComponentType<{ className?: string }>;
  }[];
}[] = [
  {
    group: "Operations",
    items: [
      { id: "overview", label: "Overview", icon: LayoutDashboard },
      { id: "applications", label: "Applications", icon: FolderKanban },
      { id: "monitoring", label: "Monitoring", icon: Activity },
      { id: "incidents", label: "Incidents", icon: ShieldAlert },
    ],
  },
  {
    group: "Intelligence",
    items: [
      { id: "ai", label: "AI Investigation", icon: BrainCircuit },
      { id: "architecture", label: "System Architecture", icon: Network },
    ],
  },
  {
    group: "Automation",
    items: [
      { id: "automation", label: "Automation Center", icon: Zap },
      { id: "recovery", label: "Recovery", icon: Wrench },
    ],
  },
  {
    group: "Delivery & Security",
    items: [
      { id: "deployments", label: "Deployments", icon: Rocket },
      { id: "security", label: "Security", icon: Lock },
      { id: "kubernetes", label: "Kubernetes", icon: Box },
    ],
  },
  {
    group: "Administration",
    items: [
      { id: "notifications", label: "Notifications", icon: Bell },
      { id: "settings", label: "Settings", icon: Settings },
    ],
  },
];

export const Sidebar: React.FC<SidebarProps> = ({
  activeTab,
  onSelectTab,
  collapsed,
  onToggleCollapse,
  mobileOpen,
  onCloseMobile,
  unreadNotifications = 0,
}) => {
  const handleSelect = (id: DashboardTab) => {
    onSelectTab(id);
    onCloseMobile();
  };

  const content = (
    <div className="flex h-full flex-col bg-navy-900">
      <div className="flex h-16 items-center justify-between border-b border-slate-800 px-4">
        <div className="flex items-center gap-3 overflow-hidden">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-cyan-500/30 bg-cyan-500/10 text-cyan-400">
            <ShieldCheck className="h-5 w-5" />
          </div>
          {!collapsed && (
            <div className="truncate">
              <span className="block text-sm font-bold tracking-tight text-slate-100">
                AegisOps AI
              </span>
              <span className="block text-[11px] text-slate-400">
                Detect. Understand. Recover.
              </span>
            </div>
          )}
        </div>

        <button
          type="button"
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          onClick={onToggleCollapse}
          className="hidden rounded-lg p-1.5 text-slate-400 hover:bg-navy-800 hover:text-slate-200 lg:inline-flex"
        >
          {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
        </button>

        <button
          type="button"
          aria-label="Close navigation menu"
          onClick={onCloseMobile}
          className="rounded-lg p-1.5 text-slate-400 hover:bg-navy-800 lg:hidden"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <nav className="flex-1 space-y-4 overflow-y-auto p-3" aria-label="Main navigation">
        {NAV_GROUPS.map((grp) => (
          <div key={grp.group} className="space-y-1">
            {!collapsed && (
              <p className="px-3 pb-1 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                {grp.group}
              </p>
            )}
            {grp.items.map((item) => {
              const Icon = item.icon;
              const isActive = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  title={collapsed ? item.label : undefined}
                  onClick={() => handleSelect(item.id)}
                  className={`flex w-full items-center justify-between rounded-lg border px-3 py-2 text-sm font-medium transition-colors ${
                    isActive
                      ? "border-blue-500/40 bg-gradient-to-r from-blue-600/20 to-indigo-600/20 text-cyan-200"
                      : "border-transparent text-slate-400 hover:bg-navy-800 hover:text-slate-200"
                  }`}
                >
                  <span className="flex items-center gap-3 truncate">
                    <Icon className="h-4 w-4 shrink-0" />
                    {!collapsed && <span className="truncate">{item.label}</span>}
                  </span>
                  {!collapsed && item.id === "notifications" && unreadNotifications > 0 && (
                    <span className="rounded-full bg-rose-500/20 px-2 py-0.5 text-[10px] font-semibold text-rose-300">
                      {unreadNotifications}
                    </span>
                  )}
                </button>
              );
            })}
          </div>
        ))}
      </nav>

      {!collapsed && (
        <div className="border-t border-slate-800 p-3">
          <div className="rounded-lg border border-slate-800 bg-navy-950/70 p-3">
            <div className="flex items-center gap-2 text-xs font-medium text-slate-300">
              <span className="h-2 w-2 rounded-full bg-emerald-400" />
              SRE Command Center
            </div>
            <p className="mt-1 text-[11px] leading-relaxed text-slate-500">
              v0.9.7 Live Verified • Policy-controlled recovery
            </p>
          </div>
        </div>
      )}
    </div>
  );

  return (
    <>
      <aside
        className={`sticky top-0 hidden h-screen shrink-0 border-r border-slate-800 transition-all duration-200 lg:block ${
          collapsed ? "w-[72px]" : "w-64"
        }`}
      >
        {content}
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div className="fixed inset-0 bg-black/60" onClick={onCloseMobile} />
          <aside className="relative z-50 w-64 border-r border-slate-800">{content}</aside>
        </div>
      )}
    </>
  );
};
