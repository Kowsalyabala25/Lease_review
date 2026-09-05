import React from 'react';
import { ShieldAlert, AlertTriangle } from 'lucide-react';

interface DisclaimerBannerProps {
  compact?: boolean;
}

export const DisclaimerBanner: React.FC<DisclaimerBannerProps> = ({ compact = false }) => {
  if (compact) {
    return (
      <div className="bg-amber-950/40 border border-amber-500/30 rounded-lg p-3 flex items-center space-x-2 text-amber-300 text-xs">
        <ShieldAlert className="w-4 h-4 text-amber-400 shrink-0" />
        <span>
          <strong className="font-semibold">AI REVIEW — HUMAN DECISION REQUIRED:</strong> Tool flags and explains deviations; does not provide legal advice or final approvals.
        </span>
      </div>
    );
  }

  return (
    <div className="bg-gradient-to-r from-red-950/30 via-amber-950/20 to-slate-900 border border-amber-500/30 rounded-xl p-4 shadow-sm">
      <div className="flex items-start space-x-3">
        <div className="p-2 bg-amber-500/10 rounded-lg text-amber-400 shrink-0 mt-0.5">
          <AlertTriangle className="w-5 h-5" />
        </div>
        <div>
          <div className="flex items-center space-x-2">
            <h4 className="text-sm font-bold text-amber-300 tracking-wide uppercase">
              AI REVIEW — HUMAN DECISION REQUIRED
            </h4>
            <span className="text-[10px] bg-red-500/20 text-red-300 font-semibold px-2 py-0.5 rounded border border-red-500/30">
              NON-BINDING ADVISORY
            </span>
          </div>
          <p className="text-xs text-slate-300 mt-1 leading-relaxed">
            This application is an AI-assisted document review tool. It flags and explains potential deviations but does not provide legal advice or automatically approve agreements. Final decisions must be made by a human reviewer.
          </p>
        </div>
      </div>
    </div>
  );
};
