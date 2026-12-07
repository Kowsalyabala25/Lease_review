import React from 'react';
import { Flame, ShieldCheck, AlertTriangle, AlertOctagon, Activity } from 'lucide-react';
import { RiskCategory, RiskExplanationItem } from '../types';

interface RiskHeatmapProps {
  riskScore: number;
  riskCategory: RiskCategory;
  categoryScores: Record<string, number>;
  riskExplanation?: RiskExplanationItem[];
}

export const RiskHeatmap: React.FC<RiskHeatmapProps> = ({
  riskScore,
  riskCategory,
  categoryScores,
  riskExplanation = [],
}) => {
  const scoreColor =
    riskScore >= 70
      ? 'text-red-400'
      : riskScore >= 45
      ? 'text-orange-400'
      : riskScore >= 20
      ? 'text-amber-400'
      : 'text-emerald-400';

  const barBg =
    riskScore >= 70
      ? 'bg-gradient-to-r from-red-600 to-rose-500'
      : riskScore >= 45
      ? 'bg-gradient-to-r from-orange-500 to-amber-500'
      : riskScore >= 20
      ? 'bg-gradient-to-r from-amber-500 to-yellow-400'
      : 'bg-gradient-to-r from-emerald-500 to-teal-400';

  const badgeStyle =
    riskCategory === 'CRITICAL'
      ? 'bg-red-500/20 text-red-300 border-red-500/40'
      : riskCategory === 'ELEVATED'
      ? 'bg-orange-500/20 text-orange-300 border-orange-500/40'
      : riskCategory === 'MODERATE'
      ? 'bg-amber-500/20 text-amber-300 border-amber-500/40'
      : 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40';

  const entries = Object.entries(categoryScores || {});

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex items-center space-x-2.5">
          <div className="p-2 rounded-xl bg-indigo-500/10 border border-indigo-500/20">
            <Activity className="w-5 h-5 text-indigo-400" />
          </div>
          <div>
            <h3 className="text-base font-bold text-white">Composite Risk Score & Category Heatmap</h3>
            <p className="text-xs text-slate-400">
              Calculated strictly from verified evidence-grounded findings and missing protections
            </p>
          </div>
        </div>

        <span className={`px-3 py-1 rounded-lg border text-xs font-bold uppercase tracking-wider self-start sm:self-center ${badgeStyle}`}>
          {riskCategory} RISK EXPOSURE
        </span>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-center">
        {/* Risk Gauge Card */}
        <div className="lg:col-span-4 bg-slate-950/70 border border-slate-800 rounded-xl p-5 flex flex-col justify-between space-y-3">
          <div className="flex items-baseline justify-between">
            <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Risk Index</span>
            <span className="text-xs text-slate-500">0 – 100 Scale</span>
          </div>

          <div className="flex items-baseline space-x-2">
            <span className={`text-5xl font-black tracking-tight ${scoreColor}`}>{riskScore}</span>
            <span className="text-sm font-semibold text-slate-500">/ 100</span>
          </div>

          <div className="w-full h-3 bg-slate-800 rounded-full overflow-hidden">
            <div
              className={`h-full rounded-full transition-all duration-500 ${barBg}`}
              style={{ width: `${Math.max(4, Math.min(100, riskScore))}%` }}
            />
          </div>

          <p className="text-[11px] text-slate-400 leading-relaxed">
            {riskScore === 0
              ? 'Zero policy deviations or missing clauses verified. Eligible for CLEAN status subject to human review.'
              : riskScore >= 70
              ? 'Severe deviations or prohibited clauses detected. Immediate Legal Counsel escalation required.'
              : riskScore >= 45
              ? 'Multiple material policy deviations detected. Targeted redlines recommended prior to signature.'
              : 'Minor or localized deviations identified. Review flagged evidence before final human sign-off.'}
          </p>
        </div>

        {/* Heatmap Cells by Category */}
        <div className="lg:col-span-8 grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
          {entries.length === 0 ? (
            <div className="col-span-full text-center text-xs text-slate-500 py-6">
              No category breakdown recorded.
            </div>
          ) : (
            entries.map(([category, pts]) => {
              const intensity =
                pts >= 35
                  ? 'border-red-500/40 bg-red-950/25 text-red-300'
                  : pts >= 20
                  ? 'border-orange-500/40 bg-orange-950/25 text-orange-300'
                  : pts > 0
                  ? 'border-amber-500/40 bg-amber-950/20 text-amber-300'
                  : 'border-emerald-500/30 bg-emerald-950/15 text-emerald-300';

              const barFill =
                pts >= 35
                  ? 'bg-red-500'
                  : pts >= 20
                  ? 'bg-orange-500'
                  : pts > 0
                  ? 'bg-amber-500'
                  : 'bg-emerald-500';

              const Icon =
                pts >= 35
                  ? AlertOctagon
                  : pts >= 20
                  ? Flame
                  : pts > 0
                  ? AlertTriangle
                  : ShieldCheck;

              return (
                <div key={category} className={`rounded-xl border p-3.5 space-y-2.5 ${intensity}`}>
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold text-white truncate pr-2">{category}</span>
                    <Icon className="w-4 h-4 shrink-0" />
                  </div>
                  <div className="flex items-baseline justify-between">
                    <span className="text-xl font-extrabold">{pts}</span>
                    <span className="text-[10px] uppercase tracking-wider opacity-80">
                      {pts === 0 ? 'Compliant' : 'Risk Pts'}
                    </span>
                  </div>
                  <div className="w-full h-1.5 bg-slate-900/80 rounded-full overflow-hidden">
                    <div
                      className={`h-full rounded-full ${barFill}`}
                      style={{ width: `${pts === 0 ? 100 : Math.min(100, pts * 2)}%`, opacity: pts === 0 ? 0.35 : 1 }}
                    />
                  </div>
                </div>
              );
            })
          )}
        </div>
      </div>

      {riskExplanation && riskExplanation.length > 0 && (
        <div className="pt-4 border-t border-slate-800 space-y-2">
          <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider block">
            Explainable Risk Score Contributions
          </span>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
            {riskExplanation.map((exp, idx) => (
              <div
                key={idx}
                className="flex items-center justify-between bg-slate-950/70 border border-slate-800 rounded-lg px-3 py-2 text-xs"
              >
                <div className="min-w-0 pr-2">
                  <div className="font-semibold text-white truncate">{exp.clause_name}</div>
                  <div className="text-[11px] text-slate-400 truncate">{exp.reason}</div>
                </div>
                <span className="font-bold text-rose-400 shrink-0">+{exp.points} pts</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
