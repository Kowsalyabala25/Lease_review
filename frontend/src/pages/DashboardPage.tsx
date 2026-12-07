import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { PlusCircle, FileText, CheckCircle2, AlertTriangle, AlertOctagon, HelpCircle, ArrowRight, Zap, BarChart3 } from 'lucide-react';
import { getDashboardMetrics, loadSampleLease, getEvaluationMetrics } from '../api/client';
import { DashboardMetrics, EvaluationMetrics } from '../types';
import { StatusBadge } from '../components/StatusBadge';
import { DisclaimerBanner } from '../components/DisclaimerBanner';

export const DashboardPage: React.FC = () => {
  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null);
  const [evalMetrics, setEvalMetrics] = useState<EvaluationMetrics | null>(null);
  const [evalLoading, setEvalLoading] = useState(false);
  const [loading, setLoading] = useState(true);
  const [sampleLoading, setSampleLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const navigate = useNavigate();

  const fetchMetrics = async () => {
    try {
      const data = await getDashboardMetrics();
      setMetrics(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchMetrics();
  }, []);

  const handleQuickDemo = async (type: 'demo' | 'clean') => {
    setSampleLoading(true);
    setErrorMsg(null);
    try {
      const review = await loadSampleLease(type);
      navigate(`/reviews/${review.id}`);
    } catch (err: any) {
      setErrorMsg(err.response?.data?.detail || 'Failed to load sample review.');
    } finally {
      setSampleLoading(false);
    }
  };

  const handleRunEvaluation = async () => {
    setEvalLoading(true);
    setErrorMsg(null);
    try {
      const data = await getEvaluationMetrics();
      setEvalMetrics(data);
    } catch (err: any) {
      setErrorMsg(err.response?.data?.detail || 'Failed to run benchmark evaluation.');
    } finally {
      setEvalLoading(false);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <DisclaimerBanner />

      {errorMsg && (
        <div className="bg-red-950/40 border border-red-500/30 rounded-xl p-3 text-xs text-red-300">
          {errorMsg}
        </div>
      )}

      {/* Header & Quick Action */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-white tracking-tight">Legal Operations Dashboard</h1>
          <p className="text-sm text-slate-400 mt-1">
            Automated lease agreement compliance monitoring & grounded evidence analysis.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            onClick={() => handleQuickDemo('demo')}
            disabled={sampleLoading}
            className="flex items-center space-x-1.5 px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 rounded-xl text-xs font-semibold transition-colors shadow-sm"
          >
            <Zap className="w-4 h-4 text-amber-400" />
            <span>{sampleLoading ? 'Analyzing...' : 'Demo Risk Lease'}</span>
          </button>

          <button
            onClick={() => handleQuickDemo('clean')}
            disabled={sampleLoading}
            className="flex items-center space-x-1.5 px-4 py-2 bg-emerald-950/50 hover:bg-emerald-900/50 text-emerald-300 border border-emerald-500/30 rounded-xl text-xs font-semibold transition-colors shadow-sm"
          >
            <CheckCircle2 className="w-4 h-4 text-emerald-400" />
            <span>{sampleLoading ? 'Analyzing...' : 'Demo CLEAN Lease'}</span>
          </button>

          <Link
            to="/new"
            className="flex items-center space-x-1.5 px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl text-xs font-semibold transition-all shadow-lg shadow-indigo-600/30"
          >
            <PlusCircle className="w-4 h-4" />
            <span>Upload Lease</span>
          </Link>
        </div>
      </div>

      {/* Metric Counters */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Total Reviews</span>
            <FileText className="w-5 h-5 text-indigo-400" />
          </div>
          <p className="text-3xl font-extrabold text-white mt-3">{metrics?.total_reviews || 0}</p>
          <p className="text-xs text-slate-400 mt-1">{metrics?.clean_reviews || 0} Clean | {(metrics?.review_required || 0) + (metrics?.high_priority_reviews || 0)} Review Required</p>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-red-400 uppercase tracking-wider">Policy Deviations</span>
            <AlertTriangle className="w-5 h-5 text-red-400" />
          </div>
          <p className="text-3xl font-extrabold text-red-400 mt-3">{metrics?.total_deviations || 0}</p>
          <p className="text-xs text-slate-400 mt-1">Identified across all analyzed leases</p>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-amber-400 uppercase tracking-wider">Missing Protections</span>
            <HelpCircle className="w-5 h-5 text-amber-400" />
          </div>
          <p className="text-3xl font-extrabold text-amber-400 mt-3">{metrics?.total_missing_protections || 0}</p>
          <p className="text-xs text-slate-400 mt-1">Silence treated as critical findings</p>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-rose-400 uppercase tracking-wider">High / Critical Risk</span>
            <AlertOctagon className="w-5 h-5 text-rose-400" />
          </div>
          <p className="text-3xl font-extrabold text-rose-400 mt-3">{metrics?.total_high_risk_findings || 0}</p>
          <p className="text-xs text-slate-400 mt-1">Requiring mandatory legal escalation</p>
        </div>
      </div>

      {/* Recent Reviews Table */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-lg font-bold text-white">Recent Lease Reviews</h2>
            <p className="text-xs text-slate-400 mt-0.5">Audited agreements with evidence grounding verification</p>
          </div>
          <Link to="/history" className="text-xs font-medium text-indigo-400 hover:text-indigo-300 flex items-center space-x-1">
            <span>View All</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>

        {loading ? (
          <div className="text-center py-12 text-slate-400">Loading metrics...</div>
        ) : !metrics?.recent_reviews || metrics.recent_reviews.length === 0 ? (
          <div className="text-center py-12 border border-dashed border-slate-800 rounded-xl">
            <FileText className="w-10 h-10 text-slate-600 mx-auto mb-3" />
            <p className="text-sm text-slate-300 font-medium">No lease agreements analyzed yet</p>
            <p className="text-xs text-slate-500 mt-1">Upload a PDF or run the demo lease to begin.</p>
            <button
              onClick={() => handleQuickDemo('demo')}
              className="mt-4 px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-semibold"
            >
              Run Demo Lease Review
            </button>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-xs text-slate-400 uppercase bg-slate-950/50 border-b border-slate-800">
                <tr>
                  <th className="px-4 py-3">Document Name</th>
                  <th className="px-4 py-3">AI Overall Status</th>
                  <th className="px-4 py-3">Risk Score</th>
                  <th className="px-4 py-3">Deviations</th>
                  <th className="px-4 py-3">Missing</th>
                  <th className="px-4 py-3">Human Status</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {metrics.recent_reviews.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-800/40 transition-colors">
                    <td className="px-4 py-3.5 font-medium text-white flex items-center space-x-2">
                      <FileText className="w-4 h-4 text-indigo-400 shrink-0" />
                      <span className="truncate max-w-xs">{r.filename}</span>
                    </td>
                    <td className="px-4 py-3.5">
                      <StatusBadge status={r.overall_status} size="sm" />
                    </td>
                    <td className="px-4 py-3.5 font-bold">
                      <span
                        className={
                          r.risk_score >= 70
                            ? 'text-red-400'
                            : r.risk_score >= 45
                            ? 'text-orange-400'
                            : r.risk_score >= 20
                            ? 'text-amber-400'
                            : 'text-emerald-400'
                        }
                      >
                        {r.risk_score}/100
                      </span>
                    </td>
                    <td className="px-4 py-3.5">
                      {r.deviation_count > 0 ? (
                        <span className="text-red-400 font-semibold">{r.deviation_count}</span>
                      ) : (
                        <span className="text-slate-500">0</span>
                      )}
                    </td>
                    <td className="px-4 py-3.5">
                      {r.missing_count > 0 ? (
                        <span className="text-amber-400 font-semibold">{r.missing_count}</span>
                      ) : (
                        <span className="text-slate-500">0</span>
                      )}
                    </td>
                    <td className="px-4 py-3.5">
                      <StatusBadge status={r.human_status} size="sm" />
                    </td>
                    <td className="px-4 py-3.5 text-right space-x-2">
                      <Link
                        to={`/reviews/${r.id}`}
                        className="text-xs font-semibold text-indigo-400 hover:text-indigo-300 px-2.5 py-1 rounded bg-indigo-500/10 hover:bg-indigo-500/20"
                      >
                        Report
                      </Link>
                      <Link
                        to={`/reviews/${r.id}/viewer`}
                        className="text-xs font-semibold text-slate-300 hover:text-white px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700"
                      >
                        Clauses
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Live Research Evaluation Benchmark Card */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center space-x-2.5">
            <div className="p-2 rounded-xl bg-indigo-500/10 border border-indigo-500/20">
              <BarChart3 className="w-5 h-5 text-indigo-400" />
            </div>
            <div>
              <h2 className="text-base font-bold text-white">Research Evaluation Benchmark (Live Metrics)</h2>
              <p className="text-xs text-slate-400">
                Measures real extraction accuracy, Precision, Recall, F1-score, risk accuracy, and latency on verified ground-truth leases.
              </p>
            </div>
          </div>

          <button
            onClick={handleRunEvaluation}
            disabled={evalLoading}
            className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:bg-slate-800 text-white rounded-xl text-xs font-bold transition-colors"
          >
            {evalLoading ? 'Evaluating...' : 'Run Benchmark Evaluation'}
          </button>
        </div>

        {evalMetrics && (
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 text-xs">
            <div className="bg-slate-950/70 border border-slate-800 rounded-xl p-3">
              <span className="text-slate-400 block">Extraction Accuracy</span>
              <span className="text-lg font-extrabold text-emerald-400">
                {(evalMetrics.clause_extraction_accuracy * 100).toFixed(1)}%
              </span>
            </div>
            <div className="bg-slate-950/70 border border-slate-800 rounded-xl p-3">
              <span className="text-slate-400 block">Precision</span>
              <span className="text-lg font-extrabold text-indigo-400">
                {(evalMetrics.clause_matching_precision * 100).toFixed(1)}%
              </span>
            </div>
            <div className="bg-slate-950/70 border border-slate-800 rounded-xl p-3">
              <span className="text-slate-400 block">Recall</span>
              <span className="text-lg font-extrabold text-indigo-400">
                {(evalMetrics.clause_matching_recall * 100).toFixed(1)}%
              </span>
            </div>
            <div className="bg-slate-950/70 border border-slate-800 rounded-xl p-3">
              <span className="text-slate-400 block">F1-Score</span>
              <span className="text-lg font-extrabold text-teal-400">
                {(evalMetrics.clause_matching_f1 * 100).toFixed(1)}%
              </span>
            </div>
            <div className="bg-slate-950/70 border border-slate-800 rounded-xl p-3">
              <span className="text-slate-400 block">Risk Accuracy</span>
              <span className="text-lg font-extrabold text-emerald-400">
                {(evalMetrics.risk_classification_accuracy * 100).toFixed(1)}%
              </span>
            </div>
            <div className="bg-slate-950/70 border border-slate-800 rounded-xl p-3">
              <span className="text-slate-400 block">Avg Latency</span>
              <span className="text-lg font-extrabold text-white">
                {evalMetrics.avg_processing_time_ms} ms
              </span>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
