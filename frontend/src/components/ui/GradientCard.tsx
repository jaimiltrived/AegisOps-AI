import React from "react";

interface GradientCardProps {
  children: React.ReactNode;
  accent?: "primary" | "ai" | "success" | "warning" | "critical";
  className?: string;
}

const ACCENT_BORDERS: Record<NonNullable<GradientCardProps["accent"]>, string> = {
  primary: "border-blue-500/30 bg-gradient-to-br from-blue-600/10 via-navy-900/90 to-indigo-600/10",
  ai: "border-violet-500/30 bg-gradient-to-br from-violet-600/10 via-navy-900/90 to-cyan-500/10",
  success: "border-emerald-500/30 bg-gradient-to-br from-emerald-600/10 via-navy-900/90 to-teal-500/10",
  warning: "border-amber-500/30 bg-gradient-to-br from-amber-600/10 via-navy-900/90 to-yellow-500/10",
  critical: "border-rose-500/40 bg-gradient-to-br from-rose-600/15 via-navy-900/90 to-red-500/10",
};

export const GradientCard: React.FC<GradientCardProps> = ({
  children,
  accent = "primary",
  className = "",
}) => {
  return (
    <div className={`rounded-xl border p-5 backdrop-blur-sm ${ACCENT_BORDERS[accent]} ${className}`}>
      {children}
    </div>
  );
};
