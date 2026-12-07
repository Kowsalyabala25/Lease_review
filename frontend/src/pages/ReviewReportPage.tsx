import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { Download, UserCheck, ArrowLeft, Calendar, Layers, GitCompare, Table2, Clock, ListChecks, MessageSquareText, ScanText } from 'lucide-react';
import { getReview, downloadReportWithAuth, getAuditTrail } from '../api/client';
import { Review, HumanReviewLog } from '../types';
import { StatusBadge } from '../components/StatusBadge';
import { DisclaimerBanner } from '../components/DisclaimerBanner';
import { MetricsCards } from '../components/MetricsCards';
import { SignerSummaryCard } from '../components/SignerSummaryCard';
import { FindingCard } from '../components/FindingCard';
import { HumanReviewModal } from '../components/HumanReviewModal';
import { RiskHeatmap } from '../components/RiskHeatmap';
import { ComparisonTable } from '../components/ComparisonTable';
import { AuditTrailTimeline } from '../components/AuditTrailTimeline';
import { LeaseQAPanel } from '../components/LeaseQAPanel';

export const ReviewReportPage: React.FC = () => {
  const { reviewId } = useParams<{ reviewId: string }>();
  const [review, setReview] = useState<Review | null>(null);
  const [auditLogs, setAuditLogs] = useState<HumanReviewLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'FINDINGS' | 'MATRIX' | 'QA' | 'AUDIT'>('FINDINGS');
  const [filterType, setFilterType] = useState<'ALL' | 'DEVIATIONS' | 'MISSING' | 'MATCHES' | 'HIGH_RISK'>('ALL');
  const [adjudicateOpen, setAdjudicateOpen] = useState(false);

  const fetchReview = async () => {
    if (!reviewId) return;
    try {
      const [data, logs] = await Promise.all([getReview(reviewId), getAuditTrail(reviewId)]);
      setReview(data);
      setAuditLogs(logs);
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
            {review.extraction_method && (
              <>
                <span>•</span>
                <span className="inline-flex items-center space-x-1 text-teal-300 font-medium">
                  <ScanText className="w-3.5 h-3.5" />
                  <span>
                    {review.extraction_method === 'ocr'
                      ? `OCR Extracted (Pages ${(review.ocr_pages || []).join(', ')})`
                      : review.extraction_method === 'hybrid'
                      ? `Hybrid Native + OCR (Pages ${(review.ocr_pages || []).join(', ')})`
                      : 'Native Text'}
                  </span>
                </span>
              </>
            )}
            <span>•</span>
            <Link
              to={`/reviews/${review.id}/viewer`}
              className="text-indigo-400 hover:text-indigo-300 font-medium flex items-center space-x-1"
            >
              <Layers className="w-3.5 h-3.5" />
              <span>Evidence Viewer</span>
            </Link>
            <span>•</span>
            <Link
              to="/compare"
              className="text-indigo-400 hover:text-indigo-300 font-medium flex items-center space-x-1"
            >
              <GitCompare className="w-3.5 h-3.5" />
              <span>Compare Version</span>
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

          <button
            onClick={() => downloadReportWithAuth(review.id, 'pdf', review.filename)}
            className="flex items-center space-x-1.5 px-3.5 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-xl text-xs font-semibold border border-slate-700 transition-colors"
          >
            <Download className="w-4 h-4 text-red-400" />
            <span>Export PDF</span>
          </button>

          <button
            onClick={() => downloadReportWithAuth(review.id, 'json', review.filename)}
            className="flex items-center space-x-1.5 px-3.5 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-xl text-xs font-semibold border border-slate-700 transition-colors"
          >
            <Download className="w-4 h-4 text-emerald-400" />
            <span>Export JSON</span>
          </button>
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

      {/* Risk Score & Category Heatmap */}
      <RiskHeatmap
        riskScore={review.risk_score || 0}
        riskCategory={review.risk_category || 'LOW'}
        categoryScores={review.category_scores || {}}
        riskExplanation={review.risk_explanation || []}
      />

      {/* Signer-Friendly 3-4 Key Points Summary */}
      <SignerSummaryCard points={review.signer_summary} />

      {/* Section Navigation Tabs */}
      <div className="flex flex-wrap items-center gap-2 border-b border-slate-800 pb-3">
        <button
          onClick={() => setActiveTab('FINDINGS')}
          className={`flex items-center space-x-1.5 px-4 py-2 rounded-xl text-xs font-bold transition-colors ${
            activeTab === 'FINDINGS'
              ? 'bg-indigo-600 text-white shadow-sm'
              : 'bg-slate-900 text-slate-400 hover:text-white border border-slate-800'
          }`}
        >
          <ListChecks className="w-4 h-4" />
          <span>Clause Findings ({review.findings.length})</span>
        </button>

        <button
          onClick={() => setActiveTab('MATRIX')}
          className={`flex items-center space-x-1.5 px-4 py-2 rounded-xl text-xs font-bold transition-colors ${
            activeTab === 'MATRIX'
              ? 'bg-indigo-600 text-white shadow-sm'
              : 'bg-slate-900 text-slate-400 hover:text-white border border-slate-800'
          }`}
        >
          <Table2 className="w-4 h-4" />
          <span>Standard vs. Agreement Matrix ({review.comparison_matrix?.length || 0})</span>
        </button>

        <button
          onClick={() => setActiveTab('QA')}
          className={`flex items-center space-x-1.5 px-4 py-2 rounded-xl text-xs font-bold transition-colors ${
            activeTab === 'QA'
              ? 'bg-teal-600 text-white shadow-sm'
              : 'bg-slate-900 text-slate-400 hover:text-white border border-slate-800'
          }`}
        >
          <MessageSquareText className="w-4 h-4" />
          <span>Ask AI (Grounded Q&A)</span>
        </button>

        <button
          onClick={() => setActiveTab('AUDIT')}
          className={`flex items-center space-x-1.5 px-4 py-2 rounded-xl text-xs font-bold transition-colors ${
            activeTab === 'AUDIT'
              ? 'bg-purple-600 text-white shadow-sm'
              : 'bg-slate-900 text-slate-400 hover:text-white border border-slate-800'
          }`}
        >
          <Clock className="w-4 h-4" />
          <span>SQLite Audit Trail ({auditLogs.length})</span>
        </button>
      </div>

      {/* Findings Section */}
      {activeTab === 'FINDINGS' && (
        <div className="space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <h2 className="text-lg font-bold text-white">Clause-by-Clause Findings</h2>
              <p className="text-xs text-slate-400">
                Grounded findings with exact quotes, page numbers, and human adjudication actions
              </p>
            </div>

            {/* Filter Pills */}
            <div className="flex flex-wrap items-center gap-1 bg-slate-900 border border-slate-800 p-1 rounded-xl">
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
      )}

      {activeTab === 'MATRIX' && (
        <ComparisonTable matrix={review.comparison_matrix || []} />
      )}

      {activeTab === 'QA' && (
        <LeaseQAPanel reviewId={review.id} />
      )}

      {activeTab === 'AUDIT' && (
        <AuditTrailTimeline logs={auditLogs} />
      )}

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
