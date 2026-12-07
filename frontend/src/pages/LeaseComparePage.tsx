import React, { useEffect, useState } from 'react';
import { GitCompare, ArrowRight, TrendingDown, TrendingUp, Minus, CheckCircle2, AlertTriangle, Zap } from 'lucide-react';
import { listReviews, compareLeases, loadSampleLease } from '../api/client';
import { ReviewListItem, LeaseComparisonResponse } from '../types';
import { DisclaimerBanner } from '../components/DisclaimerBanner';
import { StatusBadge } from '../components/StatusBadge';

export const LeaseComparePage: React.FC = () => {
  const [reviews, setReviews] = useState<ReviewListItem[]>([]);
  const [v1Id, setV1Id] = useState<string>('');
  const [v2Id, setV2Id] = useState<string>('');
  const [comparison, setComparison] = useState<LeaseComparisonResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [initLoading, setInitLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const loadList = async () => {
    try {
      const data = await listReviews();
      setReviews(data);
      if (data.length >= 2) {
        setV1Id(data[1].id);
        setV2Id(data[0].id);
      } else if (data.length === 1) {
        setV1Id(data[0].id);
        setV2Id(data[0].id);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setInitLoading(false);
    }
  };

  useEffect(() => {
    loadList();
  }, []);

  const handleCompare = async (firstId = v1Id, secondId = v2Id) => {
    if (!firstId || !secondId) return;
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await compareLeases(firstId, secondId);
      setComparison(res);
    } catch (err: any) {
      setErrorMsg(err.response?.data?.detail || 'Failed to compare selected lease versions.');
    } finally {
      setLoading(false);
    }
  };

  const handleQuickDemoCompare = async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const v1 = await loadSampleLease('demo');
      const v2 = await loadSampleLease('clean');
      await loadList();
      setV1Id(v1.id);
      setV2Id(v2.id);
      const res = await compareLeases(v1.id, v2.id);
      setComparison(res);
    } catch (err: any) {
      setErrorMsg(err.response?.data?.detail || 'Failed to run V1 vs V2 demo comparison.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <DisclaimerBanner compact />

      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-white tracking-tight">
            Lease Version Comparison (V1 vs V2)
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Track redline progress, resolved deviations, and composite risk reduction across lease drafts.
          </p>
        </div>

        <button
          onClick={handleQuickDemoCompare}
          disabled={loading}
          className="flex items-center space-x-1.5 px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 rounded-xl text-xs font-semibold transition-colors"
        >
          <Zap className="w-4 h-4 text-amber-400" />
          <span>{loading ? 'Running...' : 'Compare Demo V1 vs Clean V2'}</span>
        </button>
      </div>

      {/* Version Picker */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm">
        {initLoading ? (
          <div className="text-xs text-slate-400">Loading reviewed documents...</div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-11 gap-4 items-end">
            <div className="md:col-span-4">
              <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wider mb-1.5">
                Baseline Draft (Version 1)
              </label>
              <select
                value={v1Id}
                onChange={(e) => setV1Id(e.target.value)}
                className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2.5 text-xs text-white focus:outline-none focus:border-indigo-500"
              >
                <option value="">Select V1 agreement...</option>
                {reviews.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.filename} — Risk {r.risk_score}/100 ({r.overall_status})
                  </option>
                ))}
              </select>
            </div>

            <div className="md:col-span-1 flex justify-center pb-2.5 text-slate-500">
              <ArrowRight className="w-5 h-5" />
            </div>

            <div className="md:col-span-4">
              <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wider mb-1.5">
                Revised Draft (Version 2)
              </label>
              <select
                value={v2Id}
                onChange={(e) => setV2Id(e.target.value)}
                className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2.5 text-xs text-white focus:outline-none focus:border-indigo-500"
              >
                <option value="">Select V2 agreement...</option>
                {reviews.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.filename} — Risk {r.risk_score}/100 ({r.overall_status})
                  </option>
                ))}
              </select>
            </div>

            <div className="md:col-span-2">
              <button
                onClick={() => handleCompare()}
                disabled={!v1Id || !v2Id || loading}
                className="w-full flex items-center justify-center space-x-1.5 px-4 py-2.5 bg-indigo-600 hover:bg-indigo-500 disabled:bg-slate-800 disabled:text-slate-500 text-white rounded-xl text-xs font-bold transition-colors"
              >
                <GitCompare className="w-4 h-4" />
                <span>{loading ? 'Comparing...' : 'Compare'}</span>
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Comparison Results */}
      {errorMsg && (
        <div className="bg-red-950/40 border border-red-500/30 rounded-xl p-3 text-xs text-red-300">
          {errorMsg}
        </div>
      )}

      {comparison && (
        <div className="space-y-6">
          {/* Executive Summary Banner */}
          <div className="bg-indigo-950/25 border border-indigo-500/30 rounded-2xl p-5 flex items-start space-x-3">
            {comparison.risk_score_delta < 0 ? (
              <TrendingDown className="w-6 h-6 text-emerald-400 shrink-0 mt-0.5" />
            ) : comparison.risk_score_delta > 0 ? (
              <TrendingUp className="w-6 h-6 text-red-400 shrink-0 mt-0.5" />
            ) : (
              <Minus className="w-6 h-6 text-slate-400 shrink-0 mt-0.5" />
            )}
            <div>
              <h3 className="text-sm font-bold text-white">Executive Version Delta Summary</h3>
              <p className="text-xs text-slate-200 mt-1 leading-relaxed">{comparison.executive_summary}</p>
            </div>
          </div>

          {/* KPI Delta Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5">
              <span className="text-xs text-slate-400 uppercase font-semibold">V1 Risk Score</span>
              <p className="text-3xl font-extrabold text-white mt-2">{comparison.v1_risk_score}/100</p>
              <div className="mt-2">
                <StatusBadge status={comparison.v1_status} size="sm" />
              </div>
            </div>

            <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5">
              <span className="text-xs text-slate-400 uppercase font-semibold">V2 Risk Score</span>
              <p className="text-3xl font-extrabold text-white mt-2">{comparison.v2_risk_score}/100</p>
              <div className="mt-2">
                <StatusBadge status={comparison.v2_status} size="sm" />
              </div>
            </div>

            <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5">
              <span className="text-xs text-slate-400 uppercase font-semibold">Net Risk Delta</span>
              <p
                className={`text-3xl font-extrabold mt-2 ${
                  comparison.risk_score_delta < 0
                    ? 'text-emerald-400'
                    : comparison.risk_score_delta > 0
                    ? 'text-red-400'
                    : 'text-slate-300'
                }`}
              >
                {comparison.risk_score_delta > 0 ? `+${comparison.risk_score_delta}` : comparison.risk_score_delta} pts
              </p>
              <p className="text-xs text-slate-400 mt-2">
                {comparison.risk_score_delta < 0 ? 'Risk reduced in V2' : 'No reduction'}
              </p>
            </div>

            <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5">
              <span className="text-xs text-slate-400 uppercase font-semibold">Issues Remediated</span>
              <p className="text-3xl font-extrabold text-emerald-400 mt-2">
                {comparison.resolved_deviations_count}
              </p>
              <p className="text-xs text-slate-400 mt-2">
                {comparison.remaining_deviations_count} remaining issue(s)
              </p>
            </div>
          </div>

          {/* Clause-by-Clause Delta Table */}
          <div className="bg-slate-900 border border-slate-800 rounded-2xl overflow-hidden shadow-sm">
            <div className="p-5 border-b border-slate-800">
              <h3 className="text-base font-bold text-white">Clause-by-Clause Version Diff</h3>
              <p className="text-xs text-slate-400">Detailed comparison of policy posture between V1 and V2</p>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-950/70 text-slate-400 uppercase border-b border-slate-800">
                  <tr>
                    <th className="px-4 py-3">Policy / Clause</th>
                    <th className="px-4 py-3">Change</th>
                    <th className="px-4 py-3">V1 Position</th>
                    <th className="px-4 py-3">V2 Position</th>
                    <th className="px-4 py-3">Commentary</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/80">
                  {comparison.differences.map((diff, idx) => {
                    const badgeClass =
                      diff.status_change === 'RESOLVED'
                        ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/30'
                        : diff.status_change === 'WORSENED'
                        ? 'bg-red-500/20 text-red-300 border-red-500/30'
                        : diff.status_change === 'UNCHANGED'
                        ? 'bg-amber-500/20 text-amber-300 border-amber-500/30'
                        : 'bg-slate-800 text-slate-300 border-slate-700';

                    return (
                      <tr key={`${diff.policy_name}-${idx}`} className="hover:bg-slate-800/30 align-top">
                        <td className="px-4 py-3.5">
                          <div className="font-bold text-white">{diff.policy_name}</div>
                          <div className="text-[11px] text-slate-400">{diff.category}</div>
                        </td>
                        <td className="px-4 py-3.5 whitespace-nowrap">
                          <span className={`px-2 py-0.5 rounded border text-[11px] font-bold ${badgeClass}`}>
                            {diff.status_change}
                          </span>
                        </td>
                        <td className="px-4 py-3.5 max-w-xs">
                          <span className="font-semibold text-slate-400 block mb-0.5">[{diff.v1_status}]</span>
                          <span className="text-slate-300">{diff.v1_position}</span>
                        </td>
                        <td className="px-4 py-3.5 max-w-xs">
                          <span className="font-semibold text-indigo-300 block mb-0.5">[{diff.v2_status}]</span>
                          <span className="text-slate-200">{diff.v2_position}</span>
                        </td>
                        <td className="px-4 py-3.5 text-slate-300 max-w-sm">{diff.delta_commentary}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>

          {/* Clause-Level Added / Removed / Modified Text Diff */}
          {comparison.clause_diffs && comparison.clause_diffs.length > 0 && (
            <div className="bg-slate-900 border border-slate-800 rounded-2xl overflow-hidden shadow-sm">
              <div className="p-5 border-b border-slate-800 flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h3 className="text-base font-bold text-white">Clause-Level Redline Diff (V1 → V2 Text Changes)</h3>
                  <p className="text-xs text-slate-400">
                    Highlighted additions, removals, and word-level modifications across lease sections
                  </p>
                </div>
                <div className="flex items-center space-x-2 text-[11px] font-bold">
                  <span className="px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
                    +{comparison.added_clauses_count ?? 0} Added
                  </span>
                  <span className="px-2 py-0.5 rounded bg-red-500/15 text-red-300 border border-red-500/30">
                    -{comparison.removed_clauses_count ?? 0} Removed
                  </span>
                  <span className="px-2 py-0.5 rounded bg-amber-500/15 text-amber-300 border border-amber-500/30">
                    ~{comparison.modified_clauses_count ?? 0} Modified
                  </span>
                </div>
              </div>

              <div className="divide-y divide-slate-800/80">
                {comparison.clause_diffs.map((cd, i) => {
                  const tagCls =
                    cd.change_type === 'ADDED'
                      ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/30'
                      : cd.change_type === 'REMOVED'
                      ? 'bg-red-500/20 text-red-300 border-red-500/30'
                      : cd.change_type === 'MODIFIED'
                      ? 'bg-amber-500/20 text-amber-300 border-amber-500/30'
                      : 'bg-slate-800 text-slate-400 border-slate-700';

                  return (
                    <div key={`${cd.clause_title}-${i}`} className="p-4 space-y-2 text-xs">
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-white">{cd.clause_title}</span>
                        <span className={`px-2 py-0.5 rounded border text-[10px] font-bold ${tagCls}`}>
                          {cd.change_type}
                        </span>
                      </div>
                      <div className="bg-slate-950/80 border border-slate-800 rounded-xl p-3 font-mono text-[11px] leading-relaxed">
                        {cd.highlighted_diff.map((seg, sIdx) =>
                          seg.op === 'add' ? (
                            <span key={sIdx} className="bg-emerald-500/25 text-emerald-200 px-1 rounded mx-0.5">
                              {seg.text}{' '}
                            </span>
                          ) : seg.op === 'del' ? (
                            <span key={sIdx} className="bg-red-500/25 text-red-300 line-through px-1 rounded mx-0.5">
                              {seg.text}{' '}
                            </span>
                          ) : (
                            <span key={sIdx} className="text-slate-300">
                              {seg.text}{' '}
                            </span>
                          )
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
