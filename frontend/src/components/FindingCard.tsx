import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ShieldCheck,
  AlertCircle,
  HelpCircle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Edit3,
  ExternalLink,
  Check,
  Flag,
  XCircle,
} from 'lucide-react';
import { Finding, HumanFindingAction, SeverityLevel } from '../types';
import { SeverityBadge } from './SeverityBadge';
import { adjudicateFinding } from '../api/client';

interface FindingCardProps {
  finding: Finding;
  reviewId: string;
  onUpdate?: () => void;
}

export const FindingCard: React.FC<FindingCardProps> = ({ finding, reviewId, onUpdate }) => {
  const [expanded, setExpanded] = useState(true);
  const [overrideOpen, setOverrideOpen] = useState(false);
  const [action, setAction] = useState<HumanFindingAction>(
    finding.human_action && finding.human_action !== 'PENDING'
      ? finding.human_action
      : 'KEEP_AS_FLAGGED'
  );
  const [overrideSeverity, setOverrideSeverity] = useState<SeverityLevel>(finding.severity);
  const [rationale, setRationale] = useState(finding.human_override_comment || '');
  const [reviewerName, setReviewerName] = useState(finding.resolved_by || 'Legal Operations Specialist');
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const submitAdjudication = async (
    chosenAction: HumanFindingAction,
    chosenRationale: string,
    chosenSeverity?: SeverityLevel
  ) => {
    setLoading(true);
    setErrorMsg(null);
    try {
      await adjudicateFinding(reviewId, finding.id, {
        action: chosenAction,
        override_severity: chosenAction === 'OVERRIDE_SEVERITY' ? chosenSeverity : undefined,
        rationale: chosenRationale || `Marked as ${chosenAction.replace(/_/g, ' ').toLowerCase()}`,
        reviewer_name: reviewerName || 'Legal Operations Specialist',
      });
      setOverrideOpen(false);
      if (onUpdate) onUpdate();
    } catch (err: any) {
      setErrorMsg(err.response?.data?.detail || 'Failed to save adjudication action.');
    } finally {
      setLoading(false);
    }
  };

  const handleOverrideSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await submitAdjudication(action, rationale, overrideSeverity);
  };

  const isMatch = finding.finding_type === 'MATCH';
  const isDeviation = finding.finding_type === 'DEVIATION';
  const isMissing = finding.finding_type === 'MISSING';

  const cardBorder = isMatch
    ? 'border-emerald-500/30 bg-emerald-950/10'
    : isDeviation
    ? 'border-red-500/30 bg-red-950/10'
    : 'border-amber-500/30 bg-amber-950/10';

  const typeBadge = isMatch ? (
    <span className="flex items-center space-x-1 text-xs font-bold text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded border border-emerald-500/20">
      <CheckCircle2 className="w-3.5 h-3.5" />
      <span>MATCH</span>
    </span>
  ) : isDeviation ? (
    <span className="flex items-center space-x-1 text-xs font-bold text-red-400 bg-red-500/10 px-2 py-0.5 rounded border border-red-500/20">
      <AlertCircle className="w-3.5 h-3.5" />
      <span>DEVIATION</span>
    </span>
  ) : (
    <span className="flex items-center space-x-1 text-xs font-bold text-amber-400 bg-amber-500/10 px-2 py-0.5 rounded border border-amber-500/20">
      <HelpCircle className="w-3.5 h-3.5" />
      <span>MISSING</span>
    </span>
  );

  const hasHumanAction = finding.human_action && finding.human_action !== 'PENDING';

  return (
    <div className={`rounded-xl border ${cardBorder} p-4 transition-all duration-200 shadow-sm hover:border-slate-700`}>
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-start space-x-3">
          <div className="mt-0.5">{typeBadge}</div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h4 className="text-base font-semibold text-white">{finding.clause_name}</h4>
              <SeverityBadge severity={finding.severity} />
              {finding.compliance_level === 'PARTIAL' && (
                <span className="text-[11px] font-bold px-2 py-0.5 rounded bg-orange-500/20 text-orange-300 border border-orange-500/30">
                  PARTIAL COMPLIANCE
                </span>
              )}
              {finding.needs_human_review && (
                <span className="text-[11px] font-semibold px-2 py-0.5 rounded bg-indigo-500/15 text-indigo-300 border border-indigo-500/30">
                  Confidence {Math.round((finding.confidence_score ?? 1) * 100)}% • Review Flagged
                </span>
              )}
              <span className="text-xs text-slate-400">({finding.category})</span>
            </div>
            {finding.page_number && (
              <p className="text-xs text-slate-400 mt-0.5">
                Found on Page {finding.page_number}
                {finding.line_number ? ` • Line ${finding.line_number}` : ''}
              </p>
            )}
          </div>
        </div>

        <div className="flex items-center space-x-2 shrink-0">
          {hasHumanAction && (
            <span className="text-xs bg-purple-500/20 text-purple-300 px-2 py-0.5 rounded border border-purple-500/30 font-medium">
              {finding.human_action.replace(/_/g, ' ')}
            </span>
          )}
          <button
            onClick={() => setExpanded(!expanded)}
            className="p-1 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
          >
            {expanded ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
          </button>
        </div>
      </div>

      {expanded && (
        <div className="mt-4 space-y-3 pt-3 border-t border-slate-800/60 text-sm">
          {/* Evidence Grounding */}
          <div>
            <div className="flex items-center justify-between mb-1">
              <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">
                Exact Quoted Evidence
              </span>
              {!isMissing && finding.clause_id && (
                <Link
                  to={`/reviews/${reviewId}/viewer?clauseId=${finding.clause_id}&quote=${encodeURIComponent(
                    finding.exact_quote || ''
                  )}`}
                  className="text-[11px] font-semibold text-indigo-400 hover:text-indigo-300 flex items-center space-x-1"
                >
                  <span>Inspect in Evidence Viewer</span>
                  <ExternalLink className="w-3 h-3" />
                </Link>
              )}
            </div>
            {isMissing || !finding.exact_quote ? (
              <div className="bg-slate-900/90 border border-amber-500/30 rounded-lg p-2.5 text-amber-300 text-xs italic">
                MISSING FROM AGREEMENT — The agreement is completely silent on this required protection. No relevant clause was found.
              </div>
            ) : (
              <div className="bg-slate-900/90 border border-slate-800 rounded-lg p-2.5">
                <p className="text-teal-300 font-mono text-xs leading-relaxed">"{finding.exact_quote}"</p>
                <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-[11px] text-emerald-400">
                  <div className="flex items-center space-x-2">
                    <ShieldCheck className="w-3.5 h-3.5" />
                    <span>Grounding Check: {finding.verification_note}</span>
                  </div>
                  <span className="text-slate-400">
                    Confidence: {Math.round((finding.evidence_match_score || 1) * 100)}%
                  </span>
                </div>
              </div>
            )}
          </div>

          {/* Standard vs Agreement Position */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-2.5">
              <span className="text-xs font-semibold text-indigo-300 block mb-1">Company Standard</span>
              <p className="text-slate-300 text-xs leading-relaxed">{finding.company_standard}</p>
            </div>
            <div className="bg-slate-900/60 border border-slate-800 rounded-lg p-2.5">
              <span className="text-xs font-semibold text-slate-300 block mb-1">Agreement Position</span>
              <p className="text-slate-300 text-xs leading-relaxed">{finding.agreement_position}</p>
            </div>
          </div>

          {/* Plain Explanation */}
          <div className="bg-slate-900/40 rounded-lg p-2.5 border border-slate-800/80">
            <span className="text-xs font-semibold text-slate-300 block mb-1">Plain Language Explanation</span>
            <p className="text-slate-200 text-xs leading-relaxed">{finding.plain_explanation}</p>
          </div>

          {finding.is_ambiguous && finding.ambiguous_phrases?.length > 0 && (
            <div className="bg-amber-950/25 border border-amber-500/30 rounded-lg p-2.5 space-y-1">
              <span className="text-xs font-semibold text-amber-300 block">
                Ambiguous Wording Detected (Confidence-Based Review)
              </span>
              {finding.ambiguous_phrases.map((ap, i) => (
                <p key={i} className="text-xs text-amber-200/90">
                  <span className="font-mono font-bold">"{ap.phrase}"</span> — {ap.reason}
                </p>
              ))}
            </div>
          )}

          {errorMsg && (
            <div className="bg-red-950/40 border border-red-500/30 rounded-lg p-2 text-xs text-red-300">
              {errorMsg}
            </div>
          )}

          {/* Recommended Action */}
          <div className="bg-indigo-950/20 border border-indigo-500/20 rounded-lg p-2.5">
            <span className="text-xs font-semibold text-indigo-300 block mb-1">
              Recommended Action for Human Reviewer
            </span>
            <p className="text-indigo-200 text-xs leading-relaxed italic">{finding.recommended_action}</p>
          </div>

          {/* Quick Human Actions + Override Toggle */}
          <div className="pt-2 flex flex-wrap items-center justify-between gap-2 border-t border-slate-800/50">
            <div className="flex flex-wrap items-center gap-1.5">
              {!isMatch && (
                <>
                  <button
                    type="button"
                    disabled={loading}
                    onClick={() =>
                      submitAdjudication('KEEP_AS_FLAGGED', 'Confirmed risk flag; requires landlord redline.')
                    }
                    className="inline-flex items-center space-x-1 text-[11px] font-semibold px-2.5 py-1 rounded-lg bg-red-500/10 hover:bg-red-500/20 text-red-300 border border-red-500/25 transition-colors"
                  >
                    <Flag className="w-3 h-3" />
                    <span>Keep Flagged</span>
                  </button>
                  <button
                    type="button"
                    disabled={loading}
                    onClick={() =>
                      submitAdjudication('RESOLVE_DEVIATION', 'Deviation resolved / approved by Legal Ops.')
                    }
                    className="inline-flex items-center space-x-1 text-[11px] font-semibold px-2.5 py-1 rounded-lg bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-300 border border-emerald-500/25 transition-colors"
                  >
                    <Check className="w-3 h-3" />
                    <span>Resolve</span>
                  </button>
                  <button
                    type="button"
                    disabled={loading}
                    onClick={() =>
                      submitAdjudication('DISMISS_FINDING', 'Dismissed as non-material for this transaction.')
                    }
                    className="inline-flex items-center space-x-1 text-[11px] font-semibold px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700 transition-colors"
                  >
                    <XCircle className="w-3 h-3" />
                    <span>Dismiss</span>
                  </button>
                </>
              )}
              {finding.human_override_comment && (
                <span className="text-xs text-purple-300 italic ml-1">
                  [{finding.resolved_by || 'Reviewer'}]: "{finding.human_override_comment}"
                </span>
              )}
            </div>

            <button
              onClick={() => setOverrideOpen(!overrideOpen)}
              className="ml-auto text-xs text-slate-400 hover:text-indigo-300 flex items-center space-x-1 py-1 px-2 rounded hover:bg-slate-800 transition-colors"
            >
              <Edit3 className="w-3 h-3" />
              <span>{hasHumanAction ? 'Edit Override / Audit Note' : 'Custom Override'}</span>
            </button>
          </div>

          {overrideOpen && (
            <form
              onSubmit={handleOverrideSubmit}
              className="bg-slate-950 p-3.5 rounded-xl border border-purple-500/30 space-y-2.5 mt-2"
            >
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                <div>
                  <label className="block text-[11px] text-slate-400 mb-1">Adjudication Action</label>
                  <select
                    value={action}
                    onChange={(e) => setAction(e.target.value as HumanFindingAction)}
                    className="w-full bg-slate-900 border border-slate-700 text-xs text-slate-200 rounded px-2 py-1.5"
                  >
                    <option value="KEEP_AS_FLAGGED">Keep as Flagged (Require Redline)</option>
                    <option value="RESOLVE_DEVIATION">Resolve Deviation (Exception Granted)</option>
                    <option value="OVERRIDE_SEVERITY">Override Severity Level</option>
                    <option value="DISMISS_FINDING">Dismiss Finding (Not Applicable)</option>
                  </select>
                </div>

                {action === 'OVERRIDE_SEVERITY' && (
                  <div>
                    <label className="block text-[11px] text-slate-400 mb-1">New Severity</label>
                    <select
                      value={overrideSeverity}
                      onChange={(e) => setOverrideSeverity(e.target.value as SeverityLevel)}
                      className="w-full bg-slate-900 border border-slate-700 text-xs text-slate-200 rounded px-2 py-1.5"
                    >
                      <option value="LOW">LOW</option>
                      <option value="MEDIUM">MEDIUM</option>
                      <option value="HIGH">HIGH</option>
                      <option value="CRITICAL">CRITICAL</option>
                    </select>
                  </div>
                )}

                <div>
                  <label className="block text-[11px] text-slate-400 mb-1">Reviewer Name</label>
                  <input
                    type="text"
                    value={reviewerName}
                    onChange={(e) => setReviewerName(e.target.value)}
                    className="w-full bg-slate-900 border border-slate-700 text-xs text-slate-200 rounded px-2 py-1.5"
                  />
                </div>
              </div>

              <div>
                <label className="block text-[11px] text-slate-400 mb-1">Written Justification (Audit Trail)</label>
                <input
                  type="text"
                  required
                  placeholder="Enter legal rationale for audit trail..."
                  value={rationale}
                  onChange={(e) => setRationale(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-700 text-xs text-slate-200 rounded px-2.5 py-1.5 focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div className="flex justify-end space-x-2">
                <button
                  type="button"
                  onClick={() => setOverrideOpen(false)}
                  className="text-xs px-2.5 py-1 text-slate-400 hover:text-white"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={loading}
                  className="text-xs bg-purple-600 hover:bg-purple-500 text-white font-medium px-3 py-1.5 rounded-lg"
                >
                  {loading ? 'Saving...' : 'Save to Audit Trail'}
                </button>
              </div>
            </form>
          )}
        </div>
      )}
    </div>
  );
};
