import React from 'react';
import { CheckCircle2, AlertTriangle, AlertOctagon, Clock } from 'lucide-react';
import { ReviewOverallStatus, HumanStatus } from '../types';

interface StatusBadgeProps {
  status: ReviewOverallStatus | HumanStatus | string;
  size?: 'sm' | 'md' | 'lg';
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status, size = 'md' }) => {
  const getBadgeStyle = () => {
    switch (status) {
      case 'CLEAN':
        return {
          bg: 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400',
          icon: <CheckCircle2 className="w-4 h-4 shrink-0" />,
          label: 'CLEAN (COMPLIANT)',
        };
      case 'HIGH PRIORITY REVIEW':
        return {
          bg: 'bg-red-500/10 border-red-500/30 text-red-400',
          icon: <AlertOctagon className="w-4 h-4 shrink-0" />,
          label: 'HIGH PRIORITY REVIEW',
        };
      case 'REVIEW REQUIRED':
        return {
          bg: 'bg-amber-500/10 border-amber-500/30 text-amber-400',
          icon: <AlertTriangle className="w-4 h-4 shrink-0" />,
          label: 'REVIEW REQUIRED',
        };
      case 'REVIEWED_ACCEPTED':
        return {
          bg: 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400',
          icon: <CheckCircle2 className="w-4 h-4 shrink-0" />,
          label: 'HUMAN: ACCEPTED',
        };
      case 'REVIEWED_REJECTED':
        return {
          bg: 'bg-rose-500/10 border-rose-500/30 text-rose-400',
          icon: <AlertOctagon className="w-4 h-4 shrink-0" />,
          label: 'HUMAN: REJECTED',
        };
      case 'REVIEWED_FLAGGED_FOR_LEGAL':
        return {
          bg: 'bg-purple-500/10 border-purple-500/30 text-purple-400',
          icon: <AlertTriangle className="w-4 h-4 shrink-0" />,
          label: 'HUMAN: ESCALATED TO LEGAL',
        };
      case 'PENDING_REVIEW':
      default:
        return {
          bg: 'bg-slate-500/10 border-slate-500/30 text-slate-300',
          icon: <Clock className="w-4 h-4 shrink-0" />,
          label: 'PENDING ADJUDICATION',
        };
    }
  };

  const style = getBadgeStyle();
  const sizeClass = size === 'sm' ? 'text-xs px-2 py-0.5' : size === 'lg' ? 'text-sm px-3.5 py-1.5' : 'text-xs px-2.5 py-1';

  return (
    <span className={`inline-flex items-center space-x-1.5 rounded-full font-semibold border ${style.bg} ${sizeClass}`}>
      {style.icon}
      <span>{style.label}</span>
    </span>
  );
};
