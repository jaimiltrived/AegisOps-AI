import React from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, CheckCheck } from "lucide-react";
import { notificationsApi } from "../../api/endpoints";
import { StatusBadge } from "../StatusBadge";

export const NotificationsPanel: React.FC = () => {
  const qc = useQueryClient();
  const notifQuery = useQuery({
    queryKey: ["notifications"],
    queryFn: () => notificationsApi.list(false),
    refetchInterval: 15000,
  });

  const readMut = useMutation({
    mutationFn: notificationsApi.markRead,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["notifications"] }),
  });

  const readAllMut = useMutation({
    mutationFn: notificationsApi.markAllRead,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["notifications"] }),
  });

  const items = notifQuery.data || [];

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">In-App Notifications</h1>
          <p className="text-sm text-slate-400">
            Real-time alerts for incidents, recovery approvals/executions, and security scans.
          </p>
        </div>
        <button
          type="button"
          onClick={() => readAllMut.mutate()}
          disabled={readAllMut.isPending}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-navy-800 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-navy-700"
        >
          <CheckCheck className="h-3.5 w-3.5" />
          Mark All Read
        </button>
      </div>

      <div className="space-y-3">
        {items.map((n) => (
          <div
            key={n.id}
            className={`flex flex-wrap items-start justify-between gap-3 rounded-xl border p-4 ${
              n.is_read
                ? "border-slate-800 bg-navy-900/50"
                : "border-blue-500/30 bg-navy-800/90"
            }`}
          >
            <div className="flex items-start gap-3">
              <Bell className={`mt-0.5 h-4 w-4 ${n.is_read ? "text-slate-500" : "text-blue-400"}`} />
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-sm font-semibold text-slate-100">{n.title}</span>
                  <StatusBadge
                    label={n.severity}
                    variant={n.severity === "Critical" ? "critical" : n.severity === "High" ? "degraded" : "live"}
                  />
                  {!n.is_read && <StatusBadge label="UNREAD" variant="live" />}
                </div>
                <p className="mt-1 text-xs text-slate-300">{n.message}</p>
                <p className="mt-1 text-[11px] text-slate-500">
                  {n.category} • {new Date(n.created_at).toLocaleString()}
                </p>
              </div>
            </div>
            {!n.is_read && (
              <button
                type="button"
                onClick={() => readMut.mutate(n.id)}
                className="rounded border border-slate-700 px-2.5 py-1 text-xs text-slate-300 hover:bg-navy-700"
              >
                Mark Read
              </button>
            )}
          </div>
        ))}
        {items.length === 0 && (
          <div className="rounded-xl border border-slate-800 bg-navy-800/80 p-8 text-center text-xs text-slate-400">
            No notifications recorded yet.
          </div>
        )}
      </div>
    </div>
  );
};
