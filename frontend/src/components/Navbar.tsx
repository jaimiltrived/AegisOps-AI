import React from "react";
import { Bell, LogOut, Menu, Monitor, Moon, RefreshCw, Search, Shield, Sun } from "lucide-react";
import { useTheme, type ThemeMode } from "../context/ThemeContext";
import type { HealthResponse, User } from "../types";
import { StatusBadge } from "./StatusBadge";

interface NavbarProps {
  user: User;
  health?: HealthResponse;
  environment: string;
  onChangeEnvironment: (env: string) => void;
  searchQuery: string;
  onSearchChange: (q: string) => void;
  unreadNotifications: number;
  onOpenNotifications: () => void;
  onOpenMobileMenu: () => void;
  isRefreshing: boolean;
  onRefresh: () => void;
  onLogout: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  user,
  health,
  environment,
  onChangeEnvironment,
  searchQuery,
  onSearchChange,
  unreadNotifications,
  onOpenNotifications,
  onOpenMobileMenu,
  isRefreshing,
  onRefresh,
  onLogout,
}) => {
  const apiHealthy = health?.status === "healthy";
  const { theme, setTheme } = useTheme();

  return (
    <header className="sticky top-0 z-30 flex h-16 shrink-0 items-center justify-between gap-3 border-b border-slate-800 bg-navy-900/95 px-4 backdrop-blur-md lg:px-6">
      <div className="flex items-center gap-3">
        <button
          type="button"
          aria-label="Open navigation menu"
          onClick={onOpenMobileMenu}
          className="rounded-lg border border-slate-800 p-2 text-slate-300 hover:bg-navy-800 lg:hidden"
        >
          <Menu className="h-4 w-4" />
        </button>

        <StatusBadge
          label={health ? `API: ${health.status.toUpperCase()}` : "API: CHECKING"}
          variant={apiHealthy ? "healthy" : "degraded"}
        />

        <select
          aria-label="Environment filter"
          value={environment}
          onChange={(e) => onChangeEnvironment(e.target.value)}
          className="hidden rounded-lg border border-slate-700 bg-navy-950 px-2.5 py-1.5 text-xs text-slate-200 sm:block"
        >
          <option value="all">All Environments</option>
          <option value="production">Production</option>
          <option value="staging">Staging</option>
          <option value="development">Development</option>
        </select>

        <div className="relative hidden md:block">
          <Search className="pointer-events-none absolute left-2.5 top-2 h-3.5 w-3.5 text-slate-500" />
          <input
            type="search"
            aria-label="Global search"
            value={searchQuery}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder="Search apps, incidents..."
            className="w-48 rounded-lg border border-slate-700/80 bg-navy-950 py-1.5 pl-8 pr-3 text-xs text-slate-200 placeholder-slate-500 focus:border-cyan-500 focus:outline-none lg:w-64"
          />
        </div>
      </div>

      <div className="flex items-center gap-2.5">
        <div
          role="group"
          aria-label="Theme selector"
          className="hidden items-center rounded-lg border border-slate-700 bg-navy-950 p-0.5 sm:inline-flex"
        >
          {(
            [
              { id: "light", label: "Light theme", icon: Sun },
              { id: "dark", label: "Dark theme", icon: Moon },
              { id: "system", label: "System theme", icon: Monitor },
            ] as { id: ThemeMode; label: string; icon: React.ComponentType<{ className?: string }> }[]
          ).map((item) => {
            const Icon = item.icon;
            const active = theme === item.id;
            return (
              <button
                key={item.id}
                type="button"
                aria-label={item.label}
                aria-pressed={active}
                onClick={() => setTheme(item.id)}
                className={`rounded-md p-1.5 transition-colors ${
                  active
                    ? "bg-blue-600 text-white"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
              </button>
            );
          })}
        </div>

        <button
          type="button"
          aria-label="Notifications"
          onClick={onOpenNotifications}
          className="relative rounded-lg border border-slate-700 bg-navy-800 p-2 text-slate-300 hover:bg-navy-700"
        >
          <Bell className="h-4 w-4" />
          {unreadNotifications > 0 && (
            <span className="absolute -right-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-rose-500 px-1 text-[10px] font-bold text-white">
              {unreadNotifications}
            </span>
          )}
        </button>

        <button
          type="button"
          onClick={onRefresh}
          disabled={isRefreshing}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-navy-800 px-3 py-1.5 text-xs font-medium text-slate-200 transition-colors hover:bg-navy-700 disabled:opacity-50"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${isRefreshing ? "animate-spin" : ""}`} />
          <span className="hidden sm:inline">Refresh</span>
        </button>

        <div className="hidden items-center gap-2 rounded-lg border border-slate-800 bg-navy-950 px-3 py-1.5 md:flex">
          <Shield className="h-3.5 w-3.5 text-cyan-400" />
          <span className="text-xs font-medium text-slate-200">{user.username}</span>
          <span className="rounded bg-cyan-500/15 px-1.5 py-0.5 text-[10px] font-medium text-cyan-300">
            {user.role}
          </span>
        </div>

        <button
          type="button"
          onClick={onLogout}
          className="inline-flex items-center gap-1.5 rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-1.5 text-xs font-medium text-rose-300 transition-colors hover:bg-rose-500/20"
        >
          <LogOut className="h-3.5 w-3.5" />
          <span className="hidden sm:inline">Logout</span>
        </button>
      </div>
    </header>
  );
};
