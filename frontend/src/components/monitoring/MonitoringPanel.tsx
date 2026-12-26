import React, { useState } from "react";
import { AlertsPanel } from "./AlertsPanel";
import { AnalyticsPanel } from "./AnalyticsPanel";
import { ContainersPanel } from "./ContainersPanel";
import { ReliabilityPanel } from "./ReliabilityPanel";
import { ResourceIntelligencePanel } from "./ResourceIntelligencePanel";

type MonitoringSubTab = "containers" | "alerts" | "resources" | "costs" | "reliability";

export const MonitoringPanel: React.FC = () => {
  const [subTab, setSubTab] = useState<MonitoringSubTab>("containers");

  const tabs: { id: MonitoringSubTab; label: string }[] = [
    { id: "containers", label: "Docker Containers" },
    { id: "alerts", label: "Alerts & Thresholds" },
    { id: "resources", label: "Resource Trends" },
    { id: "costs", label: "Cost Estimates" },
    { id: "reliability", label: "SRE Reliability" },
  ];

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div className="flex flex-wrap gap-2 border-b border-slate-800 pb-3">
        {tabs.map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setSubTab(t.id)}
            className={`rounded-lg px-3.5 py-2 text-xs font-semibold transition-colors ${
              subTab === t.id
                ? "bg-cyan-500/15 text-cyan-300 border border-cyan-500/30"
                : "text-slate-400 hover:bg-navy-800 hover:text-slate-200 border border-transparent"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {subTab === "containers" && <ContainersPanel />}
      {subTab === "alerts" && <AlertsPanel />}
      {subTab === "resources" && <ResourceIntelligencePanel />}
      {subTab === "costs" && <AnalyticsPanel />}
      {subTab === "reliability" && <ReliabilityPanel />}
    </div>
  );
};
