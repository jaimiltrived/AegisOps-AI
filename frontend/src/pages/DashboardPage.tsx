import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { notificationsApi, systemApi } from "../api/endpoints";
import { ModeSelector, type SystemMode } from "../components/ModeSelector";
import { Navbar } from "../components/Navbar";
import { Sidebar, type DashboardTab } from "../components/Sidebar";
import { AIInvestigationPanel } from "../components/monitoring/AIInvestigationPanel";
import { ArchitectureTopology } from "../components/monitoring/ArchitectureTopology";
import { AutomationPanel } from "../components/monitoring/AutomationPanel";
import { DeploymentsPanel } from "../components/monitoring/DeploymentsPanel";
import { IncidentsPanel } from "../components/monitoring/IncidentsPanel";
import { KubernetesPanel } from "../components/monitoring/KubernetesPanel";
import { MonitoringPanel } from "../components/monitoring/MonitoringPanel";
import { NotificationsPanel } from "../components/monitoring/NotificationsPanel";
import { OverviewPanel } from "../components/monitoring/OverviewPanel";
import { ProjectsPanel } from "../components/monitoring/ProjectsPanel";
import { RecoveryPanel } from "../components/monitoring/RecoveryPanel";
import { SecurityPanel } from "../components/monitoring/SecurityPanel";
import { SettingsPanel } from "../components/monitoring/SettingsPanel";
import { useAuth } from "../context/AuthContext";

const MODE_TO_TAB: Record<SystemMode, DashboardTab> = {
  overview: "overview",
  monitor: "monitoring",
  ai: "ai",
  recovery: "recovery",
  delivery: "deployments",
  security: "security",
  infrastructure: "architecture",
};

const TAB_TO_MODE: Record<DashboardTab, SystemMode> = {
  overview: "overview",
  applications: "overview",
  monitoring: "monitor",
  incidents: "ai",
  ai: "ai",
  automation: "recovery",
  recovery: "recovery",
  deployments: "delivery",
  security: "security",
  kubernetes: "infrastructure",
  architecture: "infrastructure",
  notifications: "overview",
  settings: "overview",
};

export const DashboardPage: React.FC = () => {
  const { user, logout } = useAuth();
  const qc = useQueryClient();
  const [activeTab, setActiveTab] = useState<DashboardTab>("overview");
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [environment, setEnvironment] = useState("all");
  const [searchQuery, setSearchQuery] = useState("");

  const healthQuery = useQuery({
    queryKey: ["system-health"],
    queryFn: systemApi.health,
    refetchInterval: 30000,
  });

  const unreadQuery = useQuery({
    queryKey: ["notifications-unread"],
    queryFn: () => notificationsApi.list(true),
    refetchInterval: 15000,
  });

  const handleRefresh = () => {
    healthQuery.refetch();
    unreadQuery.refetch();
    qc.invalidateQueries({ queryKey: ["monitoring-overview"] });
    qc.invalidateQueries({ queryKey: ["monitoring-containers"] });
    qc.invalidateQueries({ queryKey: ["monitoring-metrics"] });
    qc.invalidateQueries({ queryKey: ["monitoring-alerts"] });
    qc.invalidateQueries({ queryKey: ["incidents"] });
    qc.invalidateQueries({ queryKey: ["deployments"] });
    qc.invalidateQueries({ queryKey: ["k8s-pods"] });
  };

  if (!user) return null;

  const unreadCount = unreadQuery.data?.length ?? 0;
  const activeMode = TAB_TO_MODE[activeTab];

  return (
    <div className="flex h-screen overflow-hidden bg-navy-950 text-slate-100">
      <Sidebar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        collapsed={sidebarCollapsed}
        onToggleCollapse={() => setSidebarCollapsed((c) => !c)}
        mobileOpen={mobileMenuOpen}
        onCloseMobile={() => setMobileMenuOpen(false)}
        unreadNotifications={unreadCount}
      />

      <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
        <Navbar
          user={user}
          health={healthQuery.data}
          environment={environment}
          onChangeEnvironment={setEnvironment}
          searchQuery={searchQuery}
          onSearchChange={setSearchQuery}
          unreadNotifications={unreadCount}
          onOpenNotifications={() => setActiveTab("notifications")}
          onOpenMobileMenu={() => setMobileMenuOpen(true)}
          isRefreshing={healthQuery.isFetching}
          onRefresh={handleRefresh}
          onLogout={logout}
        />

        <ModeSelector
          activeMode={activeMode}
          onSelectMode={(mode) => setActiveTab(MODE_TO_TAB[mode])}
        />

        <main className="flex-1 overflow-y-auto p-4 lg:p-6">
          {activeTab === "overview" && <OverviewPanel onNavigate={setActiveTab} />}
          {activeTab === "applications" && <ProjectsPanel />}
          {activeTab === "monitoring" && <MonitoringPanel />}
          {activeTab === "incidents" && <IncidentsPanel />}
          {activeTab === "ai" && <AIInvestigationPanel />}
          {activeTab === "automation" && <AutomationPanel />}
          {activeTab === "recovery" && <RecoveryPanel />}
          {activeTab === "deployments" && <DeploymentsPanel />}
          {activeTab === "security" && <SecurityPanel />}
          {activeTab === "kubernetes" && <KubernetesPanel />}
          {activeTab === "architecture" && <ArchitectureTopology />}
          {activeTab === "notifications" && <NotificationsPanel />}
          {activeTab === "settings" && <SettingsPanel user={user} />}
        </main>
      </div>
    </div>
  );
};
