import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { ArrowLeft, BookOpen, Layers, ShieldCheck, AlertTriangle } from 'lucide-react';
import { getReview, getReviewClauses } from '../api/client';
import { Review, ExtractedClause } from '../types';
import { DisclaimerBanner } from '../components/DisclaimerBanner';
import { StatusBadge } from '../components/StatusBadge';

export const ClauseViewerPage: React.FC = () => {
  const { reviewId } = useParams<{ reviewId: string }>();
  const [review, setReview] = useState<Review | null>(null);
  const [clauses, setClauses] = useState<ExtractedClause[]>([]);
  const [selectedClause, setSelectedClause] = useState<ExtractedClause | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      if (!reviewId) return;
      try {
        const [revData, clauseData] = await Promise.all([
          getReview(reviewId),
          getReviewClauses(reviewId),
        ]);
        setReview(revData);
        setClauses(clauseData);
        if (clauseData.length > 0) setSelectedClause(clauseData[0]);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [reviewId]);

  if (loading) {
    return <div className="p-8 text-center text-slate-400">Loading agreement clauses...</div>;
  }

  if (!review) {
    return <div className="p-8 text-center text-red-400">Review not found.</div>;
  }

  const selectedFindings = review.findings.filter(
    (f) => f.clause_id === selectedClause?.id
  );

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <DisclaimerBanner compact />

      {/* Header */}
      <div className="flex items-center justify-between bg-slate-900 border border-slate-800 rounded-xl p-4">
        <div className="flex items-center space-x-3">
          <Link to={`/reviews/${review.id}`} className="text-slate-400 hover:text-white">
            <ArrowLeft className="w-5 h-5" />
          </Link>
          <div>
            <h2 className="text-lg font-bold text-white">{review.filename} — Clause Navigator</h2>
            <p className="text-xs text-slate-400">Explore extracted text and matched AI findings side-by-side</p>
          </div>
        </div>
        <StatusBadge status={review.overall_status} size="sm" />
      </div>

      {/* Dual Pane Viewer */}
      <div className="grid grid-cols-1 md:grid-cols-12 gap-6 min-h-[600px]">
        {/* Left Column: Clause Index */}
        <div className="md:col-span-4 bg-slate-900 border border-slate-800 rounded-2xl p-4 space-y-2 overflow-y-auto max-h-[750px]">
          <span className="text-xs font-bold text-slate-400 uppercase tracking-wider px-2 block mb-2">
            Agreement Clauses ({clauses.length})
          </span>
          {clauses.map((c) => {
            const hasFindings = review.findings.some((f) => f.clause_id === c.id);
            const isSelected = selectedClause?.id === c.id;

            return (
              <button
                key={c.id}
                onClick={() => setSelectedClause(c)}
                className={`w-full text-left p-3 rounded-xl border transition-all ${
                  isSelected
                    ? 'bg-indigo-600/20 border-indigo-500 text-white shadow-sm'
                    : 'bg-slate-950/40 border-slate-800/80 text-slate-300 hover:bg-slate-800/60'
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold truncate max-w-[200px]">{c.title}</span>
                  <span className="text-[10px] text-slate-400">P.{c.start_page}</span>
                </div>
                <div className="flex items-center space-x-2 mt-1">
                  <span className="text-[10px] bg-slate-800 px-1.5 py-0.5 rounded text-slate-400">
                    {c.category}
                  </span>
                  {hasFindings && (
                    <span className="text-[10px] bg-red-500/20 text-red-300 px-1.5 py-0.5 rounded border border-red-500/30">
                      Findings
                    </span>
                  )}
                </div>
              </button>
            );
          })}
        </div>

        {/* Right Column: Original Text + Associated Findings */}
        <div className="md:col-span-8 space-y-4">
          {selectedClause ? (
            <>
              {/* Clause Raw Text */}
              <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm">
                <div className="flex items-center justify-between pb-3 border-b border-slate-800 mb-4">
                  <div>
                    <h3 className="text-base font-bold text-white">{selectedClause.title}</h3>
                    <p className="text-xs text-slate-400">
                      Category: {selectedClause.category} | Page {selectedClause.start_page} (Lines {selectedClause.start_line}–{selectedClause.end_line})
                    </p>
                  </div>
                </div>

                <div className="bg-slate-950 p-4 rounded-xl border border-slate-800 font-mono text-xs text-slate-200 leading-relaxed whitespace-pre-wrap">
                  {selectedClause.raw_text}
                </div>
              </div>

              {/* Clause Findings */}
              <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm space-y-3">
                <h4 className="text-sm font-bold text-white flex items-center space-x-2">
                  <ShieldCheck className="w-4 h-4 text-indigo-400" />
                  <span>AI Findings for this Clause ({selectedFindings.length})</span>
                </h4>

                {selectedFindings.length === 0 ? (
                  <p className="text-xs text-slate-400 italic">No deviations or specific findings flagged for this clause.</p>
                ) : (
                  selectedFindings.map((f) => (
                    <div
                      key={f.id}
                      className={`p-3.5 rounded-xl border ${
                        f.finding_type === 'MATCH'
                          ? 'bg-emerald-950/20 border-emerald-500/30'
                          : 'bg-red-950/20 border-red-500/30'
                      } space-y-2 text-xs`}
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-white">{f.clause_name}</span>
                        <span className="text-[10px] font-bold px-2 py-0.5 rounded uppercase border bg-slate-900 text-slate-300">
                          {f.severity}
                        </span>
                      </div>
                      <p className="text-slate-300">{f.plain_explanation}</p>
                      <div className="text-indigo-300 italic">Recommended: {f.recommended_action}</div>
                    </div>
                  ))
                )}
              </div>
            </>
          ) : (
            <div className="bg-slate-900 border border-slate-800 rounded-2xl p-12 text-center text-slate-400">
              Select a clause to view its content.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
