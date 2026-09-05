import React from 'react';
import { FileText, CheckCircle2, AlertTriangle, AlertOctagon, HelpCircle } from 'lucide-react';

interface MetricsCardsProps {
  totalClauses: number;
  matchCount: number;
  deviationCount: number;
  missingCount: number;
  highRiskCount: number;
}

export const MetricsCards: React.FC<MetricsCardsProps> = ({
  totalClauses,
  matchCount,
  deviationCount,
  missingCount,
  highRiskCount,
}) => {
  return (
    <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-3.5 flex items-center space-x-3">
        <div className="p-2.5 rounded-lg bg-slate-800 text-slate-300">
          <FileText className="w-5 h-5" />
        </div>
        <div>
          <span className="text-xs text-slate-400 font-medium">Clauses</span>
          <p className="text-xl font-bold text-white">{totalClauses}</p>
        </div>
      </div>

      <div className="bg-slate-900 border border-slate-800 rounded-xl p-3.5 flex items-center space-x-3">
        <div className="p-2.5 rounded-lg bg-emerald-500/10 text-emerald-400">
          <CheckCircle2 className="w-5 h-5" />
        </div>
        <div>
          <span className="text-xs text-slate-400 font-medium">Matches</span>
          <p className="text-xl font-bold text-emerald-400">{matchCount}</p>
        </div>
      </div>

      <div className="bg-slate-900 border border-slate-800 rounded-xl p-3.5 flex items-center space-x-3">
        <div className="p-2.5 rounded-lg bg-red-500/10 text-red-400">
          <AlertTriangle className="w-5 h-5" />
        </div>
        <div>
          <span className="text-xs text-slate-400 font-medium">Deviations</span>
          <p className="text-xl font-bold text-red-400">{deviationCount}</p>
        </div>
      </div>

      <div className="bg-slate-900 border border-slate-800 rounded-xl p-3.5 flex items-center space-x-3">
        <div className="p-2.5 rounded-lg bg-amber-500/10 text-amber-400">
          <HelpCircle className="w-5 h-5" />
        </div>
        <div>
          <span className="text-xs text-slate-400 font-medium">Missing</span>
          <p className="text-xl font-bold text-amber-400">{missingCount}</p>
        </div>
      </div>

      <div className="bg-slate-900 border border-slate-800 rounded-xl p-3.5 flex items-center space-x-3 col-span-2 sm:col-span-1">
        <div className="p-2.5 rounded-lg bg-rose-500/10 text-rose-400">
          <AlertOctagon className="w-5 h-5" />
        </div>
        <div>
          <span className="text-xs text-slate-400 font-medium">High / Critical</span>
          <p className="text-xl font-bold text-rose-400">{highRiskCount}</p>
        </div>
      </div>
    </div>
  );
};
