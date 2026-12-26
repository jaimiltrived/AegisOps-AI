import React from "react";

interface PageHeaderProps {
  title: string;
  description: string;
  helperTip?: string;
  badge?: React.ReactNode;
  actions?: React.ReactNode;
}

export const PageHeader: React.FC<PageHeaderProps> = ({
  title,
  description,
  helperTip,
  badge,
  actions,
}) => {
  return (
    <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-800/80 pb-4">
      <div className="space-y-1">
        <div className="flex flex-wrap items-center gap-2.5">
          <h1 className="text-2xl font-bold tracking-tight text-slate-100">{title}</h1>
          {badge}
        </div>
        <p className="text-sm text-slate-400">{description}</p>
        {helperTip && (
          <p className="text-xs text-cyan-400/90">{helperTip}</p>
        )}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  );
};
