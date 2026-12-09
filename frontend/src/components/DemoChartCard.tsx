import React from "react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { MetricPoint } from "../types";
import { StatusBadge } from "./StatusBadge";

interface DemoChartCardProps {
  title: string;
  subtitle: string;
  data: MetricPoint[];
}

export const DemoChartCard: React.FC<DemoChartCardProps> = ({
  title,
  subtitle,
  data,
}) => {
  return (
    <div className="rounded-xl border border-slate-800 bg-navy-800/80 p-5">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-base font-semibold text-slate-100">{title}</h3>
          <p className="text-xs text-slate-400">{subtitle}</p>
        </div>
        <StatusBadge label="DEMO DATA (Phase 2 Preview)" variant="demo" />
      </div>

      <div className="h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data} margin={{ top: 8, right: 12, left: -16, bottom: 0 }}>
            <defs>
              <linearGradient id="cpuGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#3B82F6" stopOpacity={0.35} />
                <stop offset="95%" stopColor="#3B82F6" stopOpacity={0} />
              </linearGradient>
              <linearGradient id="memGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#8B5CF6" stopOpacity={0.3} />
                <stop offset="95%" stopColor="#8B5CF6" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
            <XAxis dataKey="timestamp" stroke="#64748B" fontSize={12} />
            <YAxis stroke="#64748B" fontSize={12} unit="%" />
            <Tooltip
              contentStyle={{
                backgroundColor: "#0B0F19",
                borderColor: "#334155",
                borderRadius: "8px",
                color: "#F1F5F9",
                fontSize: "12px",
              }}
            />
            <Area
              type="monotone"
              dataKey="cpu_percent"
              name="CPU (Demo)"
              stroke="#3B82F6"
              strokeWidth={2}
              fillOpacity={1}
              fill="url(#cpuGradient)"
            />
            <Area
              type="monotone"
              dataKey="memory_percent"
              name="Memory (Demo)"
              stroke="#8B5CF6"
              strokeWidth={2}
              fillOpacity={1}
              fill="url(#memGradient)"
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
};
