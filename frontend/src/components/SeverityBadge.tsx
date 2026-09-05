import React from 'react';
import { SeverityLevel } from '../types';

interface SeverityBadgeProps {
  severity: SeverityLevel | string;
}

export const SeverityBadge: React.FC<SeverityBadgeProps> = ({ severity }) => {
  const getStyle = () => {
    switch (severity.toUpperCase()) {
      case 'CRITICAL':
        return 'bg-red-500/20 border-red-500/40 text-red-300';
      case 'HIGH':
        return 'bg-orange-500/20 border-orange-500/40 text-orange-300';
      case 'MEDIUM':
        return 'bg-amber-500/20 border-amber-500/40 text-amber-300';
      case 'LOW':
      default:
        return 'bg-blue-500/20 border-blue-500/40 text-blue-300';
    }
  };

  return (
    <span className={`text-[11px] font-bold px-2 py-0.5 rounded border uppercase tracking-wider ${getStyle()}`}>
      {severity}
    </span>
  );
};
