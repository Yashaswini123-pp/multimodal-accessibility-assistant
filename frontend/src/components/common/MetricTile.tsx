import React from 'react';

export interface MetricTileProps {
  label: string;
  value: string | number;
  unit?: string;
  status?: 'optimal' | 'warning' | 'normal' | 'standby';
  description?: string;
  icon?: React.ReactNode;
}

export const MetricTile: React.FC<MetricTileProps> = ({
  label,
  value,
  unit,
  status = 'normal',
  description,
  icon
}) => {
  const getStatusColor = () => {
    switch (status) {
      case 'optimal':
        return 'text-emerald-400 border-emerald-900/50 bg-emerald-950/20';
      case 'warning':
        return 'text-amber-400 border-amber-900/50 bg-amber-950/20';
      case 'standby':
        return 'text-cyan-400 border-cyan-900/50 bg-cyan-950/20';
      default:
        return 'text-slate-100 border-slate-800 bg-slate-900/60';
    }
  };

  return (
    <div
      className={`p-4 rounded-xl border flex flex-col justify-between transition-all ${getStatusColor()}`}
    >
      <div className="flex items-center justify-between text-slate-400 mb-2">
        <span className="text-xs font-medium uppercase tracking-wider">{label}</span>
        {icon && <span className="text-slate-400" aria-hidden="true">{icon}</span>}
      </div>

      <div className="flex items-baseline gap-1 my-1">
        <span className="text-2xl font-black tracking-tight">{value}</span>
        {unit && <span className="text-sm font-semibold text-slate-400">{unit}</span>}
      </div>

      {description && (
        <span className="text-xs text-slate-400 mt-1 line-clamp-1">{description}</span>
      )}
    </div>
  );
};
