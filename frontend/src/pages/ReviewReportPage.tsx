import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { Download, FileText, UserCheck, ShieldCheck, Filter, ArrowLeft, ExternalLink, Calendar, Layers } from 'lucide-react';
import { getReview, getExportUrl } from '../api/client';
import { Review, Finding } from '../types';
import { StatusBadge } from '../components/StatusBadge';
import { DisclaimerBanner } from '../components/DisclaimerBanner';
import { MetricsCards } from '../components/MetricsCards';
import { SignerSummaryCard } from '../components/SignerSummaryCard';
import { FindingCard } from '../components/FindingCard';
import { HumanReviewModal } from '../components/HumanReviewModal';

export const ReviewReportPage: React.FC = () => {
  const { reviewId } = useParams<{ reviewId: string }>();
  const [review, setReview] = useState<Review | null>(null);
  const [loading, setLoading] = useState(true);
  const [filterType, setFilterType] = useState<'ALL' | 'DEVIATIONS' | 'MISSING' | 'MATCHES' | 'HIGH_RISK'>('ALL');
  const [adjudicateOpen, setAdjudicateOpen] = useState(false);

  const fetchReview = async () => {
    if (!reviewId) return;
    try {
      const data = await getReview(reviewId);
      setReview(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchReview();
  }, [reviewId]);

  if (loading) {
    return (
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 text-center text-slate-400">
        Loading review findings...
      </div>
    );
  }

  if (!review) {
    return (
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 text-center text-red-400">
        Review not found.
      </div>
    );
  }

  const filteredFindings = review.findings.filter((f) => {
    if (filterType === 'DEVIATIONS') return f.finding_type === 'DEVIATION';
    if (filterType === 'MISSING') return f.finding_type === 'MISSING';
    if (filterType === 'MATCHES') return f.finding_type === 'MATCH';
    if (filterType === 'HIGH_RISK') return f.severity === 'HIGH' || f.severity === 'CRITICAL';
    return true;
  });

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <DisclaimerBanner />

      {/* Header Info */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm">
        <div className="space-y-2">
          <div className="flex items-center space-x-2">
            <Link to="/history" className="text-xs text-slate-400 hover:text-white flex items-center space-x-1">
              <ArrowLeft className="w-3.5 h-3.5" />
              <span>Back</span>
            </Link>
            <span className="text-slate-600">•</span>
            <span className="text-xs text-indigo-400 font-semibold uppercase tracking-wider">Review Report</span>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <h1 className="text-xl sm:text-2xl font-bold text-white tracking-tight">{review.filename}</h1>
            <StatusBadge status={review.overall_status} size="md" />
            <StatusBadge status={review.human_status} size="md" />
          </div>

          <div className="flex flex-wrap items-center gap-4 text-xs text-slate-400 pt-1">
            <span className="flex items-center space-x-1">
              <Calendar className="w-3.5 h-3.5" />
              <span>Reviewed {new Date(review.created_at).toLocaleDateString()}</span>
            </span>
            <span>•</span>
            <span>Format: {review.file_type.toUpperCase()}</span>
            <span>•</span>
            <span>Est. Pages: {review.page_count}</span>
            <span>•</span>
            <Link
              to={`/reviews/${review.id}/viewer`}
              className="text-indigo-400 hover:text-indigo-300 font-medium flex items-center space-x-1"
            >
              <Layers className="w-3.5 h-3.5" />
              <span>Open Clause Viewer</span>
            </Link>
          </div>
        </div>

        {/* Action Buttons */}
        <div className="flex flex-wrap items-center gap-2.5">
          <button
            onClick={() => setAdjudicateOpen(true)}
            className="flex items-center space-x-1.5 px-4 py-2 bg-purple-600 hover:bg-purple-500 text-white rounded-xl text-xs font-semibold shadow-md transition-colors"
          >
            <UserCheck className="w-4 h-4" />
            <span>Human Decision</span>
          </button>

          <a
            href={getExportUrl(review.id, 'pdf')}
            target="_blank"
            rel="noreferrer"
            className="flex items-center space-x-1.5 px-3.5 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-xl text-xs font-semibold border border-slate-700 transition-colors"
          >
            <Download className="w-4 h-4 text-red-400" />
            <span>Export PDF</span>
          </a>

          <a
            href={getExportUrl(review.id, 'json')}
            target="_blank"
            rel="noreferrer"
            className="flex items-center space-x-1.5 px-3.5 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-xl text-xs font-semibold border border-slate-700 transition-colors"
          >
            <Download className="w-4 h-4 text-emerald-400" />
            <span>Export JSON</span>
          </a>
        </div>
      </div>

      {/* Human Notes Summary Banner if Present */}
      {review.human_notes && (
        <div className="bg-purple-950/20 border border-purple-500/30 rounded-xl p-4 flex items-start space-x-3 text-xs text-purple-200">
          <UserCheck className="w-5 h-5 text-purple-400 shrink-0 mt-0.5" />
          <div>
            <div className="flex items-center space-x-2">
              <span className="font-bold text-purple-300">Human Adjudication Note ({review.reviewed_by}):</span>
            </div>
            <p className="mt-1 leading-relaxed">{review.human_notes}</p>
          </div>
        </div>
      )}

      {/* Top Metrics Cards */}
      <MetricsCards
        totalClauses={review.total_clauses}
        matchCount={review.match_count}
        deviationCount={review.deviation_count}
        missingCount={review.missing_count}
        highRiskCount={review.high_risk_count}
      />

      {/* Signer-Friendly 3-4 Key Points Summary */}
      <SignerSummaryCard points={review.signer_summary} />

      {/* Findings Section */}
      <div className="space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-bold text-white">Clause-by-Clause Findings</h2>
            <p className="text-xs text-slate-400">
              Grounded findings with exact quotes and company policy comparison
            </p>
          </div>

          {/* Filter Pills */}
          <div className="flex items-center space-x-1 bg-slate-900 border border-slate-800 p-1 rounded-xl">
            <button
              onClick={() => setFilterType('ALL')}
              className={`px-3 py-1 rounded-lg text-xs font-semibold transition-colors ${
                filterType === 'ALL' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-white'
              }`}
            >
              All ({review.findings.length})
            </button>
            <button
              onClick={() => setFilterType('DEVIATIONS')}
              className={`px-3 py-1 rounded-lg text-xs font-semibold transition-colors ${
                filterType === 'DEVIATIONS' ? 'bg-red-600 text-white' : 'text-slate-400 hover:text-white'
              }`}
            >
              Deviations ({review.deviation_count})
            </button>
            <button
              onClick={() => setFilterType('MISSING')}
              className={`px-3 py-1 rounded-lg text-xs font-semibold transition-colors ${
                filterType === 'MISSING' ? 'bg-amber-600 text-white' : 'text-slate-400 hover:text-white'
              }`}
            >
              Missing ({review.missing_count})
            </button>
            <button
              onClick={() => setFilterType('MATCHES')}
              className={`px-3 py-1 rounded-lg text-xs font-semibold transition-colors ${
                filterType === 'MATCHES' ? 'bg-emerald-600 text-white' : 'text-slate-400 hover:text-white'
              }`}
            >
              Matches ({review.match_count})
            </button>
            <button
              onClick={() => setFilterType('HIGH_RISK')}
              className={`px-3 py-1 rounded-lg text-xs font-semibold transition-colors ${
                filterType === 'HIGH_RISK' ? 'bg-rose-600 text-white' : 'text-slate-400 hover:text-white'
              }`}
            >
              High Risk ({review.high_risk_count})
            </button>
          </div>
        </div>

        {/* Findings List */}
        {filteredFindings.length === 0 ? (
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-8 text-center text-slate-400 text-sm">
            No findings in this category.
          </div>
        ) : (
          <div className="space-y-3">
            {filteredFindings.map((finding) => (
              <FindingCard
                key={finding.id}
                finding={finding}
                reviewId={review.id}
                onUpdate={fetchReview}
              />
            ))}
          </div>
        )}
      </div>

      {/* Human Review Adjudication Modal */}
      <HumanReviewModal
        review={review}
        isOpen={adjudicateOpen}
        onClose={() => setAdjudicateOpen(false)}
        onSuccess={fetchReview}
      />
    </div>
  );
};
