import React, { useState } from 'react';
import { ShieldCheck, AlertCircle, HelpCircle, CheckCircle2, ChevronDown, ChevronUp, Check, X, Edit3 } from 'lucide-react';
import { Finding } from '../types';
import { SeverityBadge } from './SeverityBadge';
import { overrideFinding } from '../api/client';

interface FindingCardProps {
  finding: Finding;
  reviewId: string;
  onUpdate?: () => void;
}

export const FindingCard: React.FC<FindingCardProps> = ({ finding, reviewId, onUpdate }) => {
  const [expanded, setExpanded] = useState(true);
  const [overrideOpen, setOverrideOpen] = useState(false);
  const [overrideType, setOverrideType] = useState('DISMISSED');
  const [overrideComment, setOverrideComment] = useState('');
  const [loading, setLoading] = useState(false);

  const handleOverrideSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      await overrideFinding(reviewId, finding.id, {
        override_type: overrideType,
        comment: overrideComment,
        reviewer_name: 'Legal Reviewer',
      });
      setOverrideOpen(false);
      if (onUpdate) onUpdate();
    } catch (err) {
      alert('Failed to save override');
    } finally {
      setLoading(false);
    }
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

  return (
    <div className={`rounded-xl border ${cardBorder} p-4 transition-all duration-200 shadow-sm hover:border-slate-700`}>
      <div className="flex items-start justify-between">
        <div className="flex items-start space-x-3">
          <div className="mt-0.5">{typeBadge}</div>
          <div>
            <div className="flex items-center space-x-2">
              <h4 className="text-base font-semibold text-white">{finding.clause_name}</h4>
              <SeverityBadge severity={finding.severity} />
              <span className="text-xs text-slate-400">({finding.category})</span>
            </div>
            {finding.page_number && (
              <p className="text-xs text-slate-400 mt-0.5">Found on Page {finding.page_number}</p>
            )}
          </div>
        </div>

        <div className="flex items-center space-x-2">
          {finding.human_override && (
            <span className="text-xs bg-purple-500/20 text-purple-300 px-2 py-0.5 rounded border border-purple-500/30 font-medium">
              Overridden: {finding.human_override_type}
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
            <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider block mb-1">
              Exact Quoted Evidence
            </span>
            {isMissing || !finding.exact_quote ? (
              <div className="bg-slate-900/90 border border-amber-500/30 rounded-lg p-2.5 text-amber-300 text-xs italic">
                MISSING FROM AGREEMENT — The agreement is completely silent on this required protection. No relevant clause was found.
              </div>
            ) : (
              <div className="bg-slate-900/90 border border-slate-800 rounded-lg p-2.5">
                <p className="text-teal-300 font-mono text-xs leading-relaxed">
                  "{finding.exact_quote}"
                </p>
                <div className="mt-2 flex items-center space-x-2 text-[11px] text-emerald-400">
                  <ShieldCheck className="w-3.5 h-3.5" />
                  <span>Grounding Check: {finding.verification_note}</span>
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

          {/* Recommended Action */}
          <div className="bg-indigo-950/20 border border-indigo-500/20 rounded-lg p-2.5">
            <span className="text-xs font-semibold text-indigo-300 block mb-1">Recommended Action for Human Reviewer</span>
            <p className="text-indigo-200 text-xs leading-relaxed italic">{finding.recommended_action}</p>
          </div>

          {/* Human Override Section */}
          <div className="pt-2 flex items-center justify-between">
            {finding.human_override_comment && (
              <p className="text-xs text-purple-300 italic">
                Reviewer Note: "{finding.human_override_comment}"
              </p>
            )}
            <button
              onClick={() => setOverrideOpen(!overrideOpen)}
              className="ml-auto text-xs text-slate-400 hover:text-indigo-300 flex items-center space-x-1 py-1 px-2 rounded hover:bg-slate-800 transition-colors"
            >
              <Edit3 className="w-3 h-3" />
              <span>{finding.human_override ? 'Edit Override' : 'Override / Adjudicate Finding'}</span>
            </button>
          </div>

          {overrideOpen && (
            <form onSubmit={handleOverrideSubmit} className="bg-slate-950 p-3 rounded-lg border border-purple-500/30 space-y-2 mt-2">
              <div className="flex items-center space-x-4">
                <label className="text-xs text-slate-300 font-medium">Action:</label>
                <select
                  value={overrideType}
                  onChange={(e) => setOverrideType(e.target.value)}
                  className="bg-slate-900 border border-slate-700 text-xs text-slate-200 rounded px-2 py-1"
                >
                  <option value="DISMISSED">Dismiss Deviation (Accept Clause)</option>
                  <option value="CONFIRMED">Confirm High Risk (Must Amend)</option>
                  <option value="MODIFIED">Mark as Negotiable</option>
                </select>
              </div>
              <input
                type="text"
                placeholder="Reason or legal justification for override..."
                value={overrideComment}
                onChange={(e) => setOverrideComment(e.target.value)}
                className="w-full bg-slate-900 border border-slate-700 text-xs text-slate-200 rounded px-2.5 py-1.5 focus:outline-none focus:border-indigo-500"
              />
              <div className="flex justify-end space-x-2">
                <button
                  type="button"
                  onClick={() => setOverrideOpen(false)}
                  className="text-xs px-2 py-1 text-slate-400 hover:text-white"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={loading}
                  className="text-xs bg-purple-600 hover:bg-purple-500 text-white font-medium px-3 py-1 rounded"
                >
                  {loading ? 'Saving...' : 'Save Adjudication'}
                </button>
              </div>
            </form>
          )}
        </div>
      )}
    </div>
  );
};
