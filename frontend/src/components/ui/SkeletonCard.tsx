import React from "react";

export const SkeletonCard: React.FC<{ className?: string }> = ({ className = "h-28" }) => (
  <div
    className={`animate-pulse rounded-xl border border-slate-800 bg-navy-800/50 ${className}`}
  />
);
