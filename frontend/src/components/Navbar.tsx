import React from "react";
import { LogOut, RefreshCw, Shield } from "lucide-react";
import type { HealthResponse, User } from "../types";
import { StatusBadge } from "./StatusBadge";

interface NavbarProps {
  user: User;
  health?: HealthResponse;
  isRefreshing: boolean;
  onRefresh: () => void;
  onLogout: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  user,
  health,
  isRefreshing,
  onRefresh,
  onLogout,
}) => {
  const apiHealthy = health?.status === "healthy";

  return (
    <header className="flex h-16 items-center justify-between border-b border-slate-800 bg-navy-900/90 px-6">
      <div className="flex items-center gap-3">
        <StatusBadge
          label={health ? `API: ${health.status.toUpperCase()}` : "API: CHECKING"}
          variant={apiHealthy ? "healthy" : "degraded"}
        />
        {health && (
          <span className="hidden text-xs text-slate-400 sm:inline">
            DB: <strong className="text-slate-200">{health.database}</strong>
          </span>
        )}
      </div>

      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onRefresh}
          disabled={isRefreshing}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-navy-800 px-3 py-1.5 text-xs font-medium text-slate-200 transition-colors hover:border-slate-600 hover:bg-navy-700 disabled:opacity-50"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${isRefreshing ? "animate-spin" : ""}`} />
          Refresh
        </button>

        <div className="hidden items-center gap-2 rounded-lg border border-slate-800 bg-navy-950 px-3 py-1.5 md:flex">
          <Shield className="h-3.5 w-3.5 text-violet-400" />
          <span className="text-xs font-medium text-slate-200">{user.username}</span>
          <span className="rounded bg-violet-500/15 px-1.5 py-0.5 text-[10px] font-medium text-violet-300">
            {user.role}
          </span>
        </div>

        <button
          type="button"
          onClick={onLogout}
          className="inline-flex items-center gap-1.5 rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-1.5 text-xs font-medium text-rose-300 transition-colors hover:bg-rose-500/20"
        >
          <LogOut className="h-3.5 w-3.5" />
          Logout
        </button>
      </div>
    </header>
  );
};
