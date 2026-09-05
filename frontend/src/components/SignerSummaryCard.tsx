import React from 'react';
import { CheckCircle2, AlertTriangle, AlertOctagon } from 'lucide-react';
import { SignerSummaryPoint } from '../types';

interface SignerSummaryCardProps {
  points: SignerSummaryPoint[];
}

export const SignerSummaryCard: React.FC<SignerSummaryCardProps> = ({ points }) => {
  if (!points || points.length === 0) return null;

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-sm">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-base font-bold text-white flex items-center space-x-2">
            <span>Essential Signer Takeaways</span>
            <span className="text-xs bg-indigo-500/20 text-indigo-300 px-2 py-0.5 rounded border border-indigo-500/30">
              Plain Language
            </span>
          </h3>
          <p className="text-xs text-slate-400 mt-0.5">
            Key points any signer must understand before signing this lease.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        {points.map((pt, idx) => {
          const isRisk = pt.impact === 'RISK';
          const isPositive = pt.impact === 'POSITIVE';

          const borderStyle = isRisk
            ? 'border-red-500/30 bg-red-950/10'
            : isPositive
            ? 'border-emerald-500/30 bg-emerald-950/10'
            : 'border-amber-500/30 bg-amber-950/10';

          const icon = isRisk ? (
            <AlertOctagon className="w-4 h-4 text-red-400 shrink-0" />
          ) : isPositive ? (
            <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
          ) : (
            <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0" />
          );

          return (
            <div key={idx} className={`p-3.5 rounded-lg border ${borderStyle} flex items-start space-x-3`}>
              <div className="mt-0.5">{icon}</div>
              <div>
                <div className="flex items-center space-x-1.5">
                  <h5 className="text-xs font-bold text-white">{pt.title}</h5>
                  <span className="text-[10px] text-slate-400">({pt.category})</span>
                </div>
                <p className="text-xs text-slate-300 mt-1 leading-relaxed">
                  {pt.plain_summary}
                </p>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
