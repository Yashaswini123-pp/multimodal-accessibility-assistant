import React from 'react';
import { ConnectionStatus } from '../../types';

export interface StatusBadgeProps {
  status: ConnectionStatus | 'active' | 'inactive' | 'permission_denied';
  label?: string;
  showDot?: boolean;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({
  status,
  label,
  showDot = true
}) => {
  const getStatusConfig = () => {
    switch (status) {
      case 'connected':
      case 'active':
        return {
          bg: 'bg-emerald-950/80',
          text: 'text-emerald-300',
          border: 'border-emerald-500/40',
          dot: 'bg-emerald-400',
          defaultLabel: 'Connected'
        };
      case 'standby':
        return {
          bg: 'bg-cyan-950/80',
          text: 'text-cyan-300',
          border: 'border-cyan-500/40',
          dot: 'bg-cyan-400',
          defaultLabel: 'Standby'
        };
      case 'connecting':
        return {
          bg: 'bg-amber-950/80',
          text: 'text-amber-300',
          border: 'border-amber-500/40',
          dot: 'bg-amber-400 animate-ping',
          defaultLabel: 'Connecting'
        };
      case 'error':
      case 'permission_denied':
        return {
          bg: 'bg-rose-950/80',
          text: 'text-rose-300',
          border: 'border-rose-500/40',
          dot: 'bg-rose-400',
          defaultLabel: status === 'permission_denied' ? 'Denied' : 'Error'
        };
      case 'disconnected':
      case 'inactive':
      default:
        return {
          bg: 'bg-slate-800/80',
          text: 'text-slate-400',
          border: 'border-slate-700',
          dot: 'bg-slate-500',
          defaultLabel: 'Inactive'
        };
    }
  };

  const config = getStatusConfig();
  const displayLabel = label || config.defaultLabel;

  return (
    <span
      role="status"
      aria-label={`Status: ${displayLabel}`}
      className={`inline-flex items-center gap-2 px-2.5 py-1 rounded-full text-xs font-semibold tracking-wide border uppercase ${config.bg} ${config.text} ${config.border}`}
    >
      {showDot && (
        <span
          className={`w-2 h-2 rounded-full shrink-0 ${config.dot}`}
          aria-hidden="true"
        />
      )}
      <span>{displayLabel}</span>
    </span>
  );
};
