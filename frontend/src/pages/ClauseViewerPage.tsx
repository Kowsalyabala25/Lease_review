import React, { useEffect, useState } from 'react';
import { useParams, useSearchParams, Link } from 'react-router-dom';
import { ArrowLeft, ShieldCheck, CheckCircle2, AlertCircle, HelpCircle, FileText, Eye } from 'lucide-react';
import { getReview, getReviewClauses, fetchDocumentBlobUrl } from '../api/client';
import { Review, ExtractedClause, Finding } from '../types';
import { DisclaimerBanner } from '../components/DisclaimerBanner';
import { StatusBadge } from '../components/StatusBadge';
import { SeverityBadge } from '../components/SeverityBadge';

function renderHighlightedText(text: string, findings: Finding[], targetQuote?: string | null) {
  const quotesToHighlight = findings
    .filter((f) => f.exact_quote && f.exact_quote.trim().length > 0)
    .map((f) => ({
      quote: f.exact_quote.trim(),
      type: f.finding_type,
      clauseName: f.clause_name,
    }));

  if (targetQuote && targetQuote.trim().length > 0 && !quotesToHighlight.some((q) => q.quote === targetQuote.trim())) {
    quotesToHighlight.unshift({ quote: targetQuote.trim(), type: 'DEVIATION', clauseName: 'Selected Evidence' });
  }

  if (quotesToHighlight.length === 0) {
    return <span>{text}</span>;
  }

  // Highlight first matching quote cleanly (and iteratively split if multiple)
  type Segment = { text: string; highlight?: { type: string; clauseName: string } };
  let segments: Segment[] = [{ text }];

  for (const item of quotesToHighlight) {
    const nextSegments: Segment[] = [];
    for (const seg of segments) {
      if (seg.highlight) {
        nextSegments.push(seg);
        continue;
      }
      const idx = seg.text.indexOf(item.quote);
      if (idx === -1) {
        nextSegments.push(seg);
      } else {
        if (idx > 0) nextSegments.push({ text: seg.text.slice(0, idx) });
        nextSegments.push({
          text: seg.text.slice(idx, idx + item.quote.length),
          highlight: { type: item.type, clauseName: item.clauseName },
        });
        const after = seg.text.slice(idx + item.quote.length);
        if (after.length > 0) nextSegments.push({ text: after });
      }
    }
    segments = nextSegments;
  }

  return (
    <>
      {segments.map((seg, i) =>
        seg.highlight ? (
          <mark
            key={i}
            title={`Verified Evidence: ${seg.highlight.clauseName}`}
            className={
              seg.highlight.type === 'MATCH'
                ? 'bg-emerald-500/25 text-emerald-200 border-b-2 border-emerald-400 px-1 rounded-sm'
                : 'bg-amber-500/30 text-amber-100 border-b-2 border-amber-400 px-1 rounded-sm'
            }
          >
            {seg.text}
          </mark>
        ) : (
          <span key={i}>{seg.text}</span>
        )
      )}
    </>
  );
}

export const ClauseViewerPage: React.FC = () => {
  const { reviewId } = useParams<{ reviewId: string }>();
  const [searchParams] = useSearchParams();
  const initialClauseId = searchParams.get('clauseId');
  const targetQuote = searchParams.get('quote');

  const [review, setReview] = useState<Review | null>(null);
  const [clauses, setClauses] = useState<ExtractedClause[]>([]);
  const [selectedClause, setSelectedClause] = useState<ExtractedClause | null>(null);
  const [viewMode, setViewMode] = useState<'CLAUSES' | 'PDF'>('CLAUSES');
  const [pdfBlobUrl, setPdfBlobUrl] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let activeBlob: string | null = null;
    const load = async () => {
      if (!reviewId) return;
      try {
        const [revData, clauseData] = await Promise.all([
          getReview(reviewId),
          getReviewClauses(reviewId),
        ]);
        setReview(revData);
        setClauses(clauseData);
        if (initialClauseId) {
          const match = clauseData.find((c) => c.id === initialClauseId);
          setSelectedClause(match || clauseData[0] || null);
        } else if (clauseData.length > 0) {
          setSelectedClause(clauseData[0]);
        }
        if (revData.file_type === 'pdf') {
          try {
            const url = await fetchDocumentBlobUrl(reviewId);
            activeBlob = url;
            setPdfBlobUrl(url);
          } catch {
            // Optional preview fallback if original file missing
          }
        }
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    load();
    return () => {
      if (activeBlob) URL.revokeObjectURL(activeBlob);
    };
  }, [reviewId, initialClauseId]);

  if (loading) {
    return <div className="p-8 text-center text-slate-400">Loading agreement evidence viewer...</div>;
  }

  if (!review) {
    return <div className="p-8 text-center text-red-400">Review not found.</div>;
  }

  const selectedFindings = review.findings.filter(
    (f) => f.clause_id === selectedClause?.id
  );
  const missingFindings = review.findings.filter((f) => f.finding_type === 'MISSING');

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <DisclaimerBanner compact />

      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3 bg-slate-900 border border-slate-800 rounded-xl p-4">
        <div className="flex items-center space-x-3">
          <Link to={`/reviews/${review.id}`} className="text-slate-400 hover:text-white">
            <ArrowLeft className="w-5 h-5" />
          </Link>
          <div>
            <h2 className="text-lg font-bold text-white">{review.filename} — Evidence Grounding Viewer</h2>
            <p className="text-xs text-slate-400">
              Inspect extracted clauses with inline highlighted verbatim quotes, verified page numbers, and PDF preview
            </p>
          </div>
        </div>
        <div className="flex items-center space-x-2">
          <div className="flex bg-slate-950 border border-slate-800 rounded-xl p-1 text-xs font-semibold">
            <button
              onClick={() => setViewMode('CLAUSES')}
              className={`flex items-center space-x-1 px-3 py-1 rounded-lg transition-colors ${
                viewMode === 'CLAUSES' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-white'
              }`}
            >
              <FileText className="w-3.5 h-3.5" />
              <span>Clause Evidence</span>
            </button>
            <button
              onClick={() => setViewMode('PDF')}
              className={`flex items-center space-x-1 px-3 py-1 rounded-lg transition-colors ${
                viewMode === 'PDF' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-white'
              }`}
            >
              <Eye className="w-3.5 h-3.5" />
              <span>Document Preview</span>
            </button>
          </div>
          <StatusBadge status={review.overall_status} size="sm" />
        </div>
      </div>

      {viewMode === 'PDF' ? (
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4 shadow-sm">
          {review.file_type === 'pdf' && pdfBlobUrl ? (
            <iframe
              src={pdfBlobUrl}
              title="Original Lease PDF Preview"
              className="w-full h-[750px] rounded-xl border border-slate-800 bg-white"
            />
          ) : (
            <div className="space-y-3 p-4">
              <div className="text-xs text-slate-400">
                Original file format is <span className="font-bold text-white">{review.file_type.toUpperCase()}</span> — showing complete extracted multi-page text below:
              </div>
              <pre className="bg-slate-950 border border-slate-800 rounded-xl p-4 text-xs font-mono text-slate-200 whitespace-pre-wrap max-h-[680px] overflow-y-auto leading-relaxed">
                {clauses.map((c) => `[Page ${c.start_page}] ${c.raw_text}`).join('\n\n')}
              </pre>
            </div>
          )}
        </div>
      ) : (
      /* Dual Pane Viewer */
      <div className="grid grid-cols-1 md:grid-cols-12 gap-6 min-h-[600px]">
        {/* Left Column: Clause Index */}
        <div className="md:col-span-4 bg-slate-900 border border-slate-800 rounded-2xl p-4 space-y-2 overflow-y-auto max-h-[750px]">
          <span className="text-xs font-bold text-slate-400 uppercase tracking-wider px-2 block mb-2">
            Agreement Clauses ({clauses.length})
          </span>
          {clauses.map((c) => {
            const clauseFindings = review.findings.filter((f) => f.clause_id === c.id);
            const hasDeviation = clauseFindings.some((f) => f.finding_type === 'DEVIATION');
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
                  <span className="text-xs font-semibold truncate max-w-[210px]">{c.title}</span>
                  <span className="text-[10px] font-semibold bg-slate-800 text-indigo-300 px-1.5 py-0.5 rounded">
                    Page {c.start_page}
                  </span>
                </div>
                <div className="flex items-center space-x-2 mt-1.5">
                  <span className="text-[10px] bg-slate-800 px-1.5 py-0.5 rounded text-slate-400">
                    {c.category}
                  </span>
                  {clauseFindings.length > 0 && (
                    <span
                      className={`text-[10px] px-1.5 py-0.5 rounded border ${
                        hasDeviation
                          ? 'bg-red-500/20 text-red-300 border-red-500/30'
                          : 'bg-emerald-500/20 text-emerald-300 border-emerald-500/30'
                      }`}
                    >
                      {clauseFindings.length} Verified Quote{clauseFindings.length > 1 ? 's' : ''}
                    </span>
                  )}
                </div>
              </button>
            );
          })}

          {missingFindings.length > 0 && (
            <div className="pt-4 mt-4 border-t border-slate-800 space-y-2">
              <span className="text-xs font-bold text-amber-400 uppercase tracking-wider px-2 block">
                Missing Clauses ({missingFindings.length})
              </span>
              {missingFindings.map((mf) => (
                <div
                  key={mf.id}
                  className="p-3 rounded-xl border border-amber-500/30 bg-amber-950/15 text-xs space-y-1"
                >
                  <div className="flex items-center space-x-1.5 text-amber-300 font-bold">
                    <HelpCircle className="w-3.5 h-3.5" />
                    <span>{mf.clause_name}</span>
                  </div>
                  <p className="text-[11px] text-amber-200/80">MISSING FROM AGREEMENT (No page / quote)</p>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Right Column: Original Text + Highlighted Evidence + Associated Findings */}
        <div className="md:col-span-8 space-y-4">
          {selectedClause ? (
            <>
              {/* Clause Raw Text with Verbatim Highlights */}
              <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm">
                <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-800 mb-4">
                  <div>
                    <h3 className="text-base font-bold text-white">{selectedClause.title}</h3>
                    <p className="text-xs text-slate-400">
                      Category: {selectedClause.category} | Page {selectedClause.start_page}
                      {selectedClause.end_page !== selectedClause.start_page ? `–${selectedClause.end_page}` : ''} (Lines{' '}
                      {selectedClause.start_line}–{selectedClause.end_line})
                    </p>
                  </div>
                  <span className="text-[11px] bg-teal-500/15 text-teal-300 border border-teal-500/30 px-2.5 py-1 rounded-lg font-medium">
                    Verbatim Evidence Highlighted
                  </span>
                </div>

                <div className="bg-slate-950 p-4 rounded-xl border border-slate-800 font-mono text-xs text-slate-200 leading-relaxed whitespace-pre-wrap">
                  {renderHighlightedText(selectedClause.raw_text, selectedFindings, targetQuote)}
                </div>
              </div>

              {/* Clause Findings */}
              <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm space-y-3">
                <h4 className="text-sm font-bold text-white flex items-center space-x-2">
                  <ShieldCheck className="w-4 h-4 text-indigo-400" />
                  <span>Verified Evidence & Findings ({selectedFindings.length})</span>
                </h4>

                {selectedFindings.length === 0 ? (
                  <p className="text-xs text-slate-400 italic">
                    No policy deviations or specific findings flagged for this clause.
                  </p>
                ) : (
                  selectedFindings.map((f) => (
                    <div
                      key={f.id}
                      className={`p-4 rounded-xl border ${
                        f.finding_type === 'MATCH'
                          ? 'bg-emerald-950/20 border-emerald-500/30'
                          : 'bg-red-950/20 border-red-500/30'
                      } space-y-2.5 text-xs`}
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center space-x-2">
                          {f.finding_type === 'MATCH' ? (
                            <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                          ) : (
                            <AlertCircle className="w-4 h-4 text-red-400" />
                          )}
                          <span className="font-bold text-white">{f.clause_name}</span>
                        </div>
                        <div className="flex items-center space-x-2">
                          <span className="text-[11px] text-slate-400">
                            Page {f.page_number || selectedClause.start_page}
                          </span>
                          <SeverityBadge severity={f.severity} />
                        </div>
                      </div>

                      {f.exact_quote && (
                        <div className="bg-slate-950/80 border border-slate-800 rounded-lg p-2.5">
                          <p className="font-mono text-teal-300">"{f.exact_quote}"</p>
                          <p className="text-[11px] text-emerald-400 mt-1">
                            ✓ {f.verification_note} ({Math.round((f.evidence_match_score || 1) * 100)}% match)
                          </p>
                        </div>
                      )}

                      <p className="text-slate-300 leading-relaxed">{f.plain_explanation}</p>
                      <div className="text-indigo-300 italic">Recommended: {f.recommended_action}</div>
                    </div>
                  ))
                )}
              </div>
            </>
          ) : (
            <div className="bg-slate-900 border border-slate-800 rounded-2xl p-12 text-center text-slate-400">
              Select a clause to view its content and verified evidence.
            </div>
          )}
        </div>
      </div>
      )}
    </div>
  );
};
