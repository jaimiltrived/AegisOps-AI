import React from "react";
import { StatusBadge } from "../StatusBadge";

interface IntegrationStatusProps {
  name: string;
  available: boolean;
  detail?: string;
}

export const IntegrationStatus: React.FC<IntegrationStatusProps> = ({
  name,
  available,
  detail,
}) => {
  return (
    <div className="flex items-center justify-between gap-2 rounded-lg border border-slate-800 bg-navy-950/70 px-3 py-2 text-xs">
      <div>
        <p className="font-medium text-slate-200">{name}</p>
        {detail && <p className="text-[11px] text-slate-400">{detail}</p>}
      </div>
      <StatusBadge
        label={available ? "CONNECTED" : "UNAVAILABLE"}
        variant={available ? "healthy" : "degraded"}
      />
    </div>
  );
};
