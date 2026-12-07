import React, { useState } from 'react';
import { UserCheck, X } from 'lucide-react';
import { adjudicateReview } from '../api/client';
import { Review } from '../types';

interface HumanReviewModalProps {
  review: Review;
  isOpen: boolean;
  onClose: () => void;
  onSuccess: () => void;
}

export const HumanReviewModal: React.FC<HumanReviewModalProps> = ({ review, isOpen, onClose, onSuccess }) => {
  const [status, setStatus] = useState(review.human_status || 'REVIEWED_FLAGGED_FOR_LEGAL');
  const [notes, setNotes] = useState(review.human_notes || '');
  const [reviewer, setReviewer] = useState(review.reviewed_by || 'Legal Operations Specialist');
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setErrorMsg(null);
    try {
      await adjudicateReview(review.id, {
        human_status: status,
        human_notes: notes,
        reviewed_by: reviewer,
      });
      onSuccess();
      onClose();
    } catch (err: any) {
      setErrorMsg(err.response?.data?.detail || 'Failed to record adjudication decision.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="bg-slate-900 border border-slate-800 rounded-2xl max-w-lg w-full p-6 shadow-2xl animate-in fade-in zoom-in duration-150">
        <div className="flex items-center justify-between pb-4 border-b border-slate-800">
          <div className="flex items-center space-x-2">
            <UserCheck className="w-5 h-5 text-indigo-400" />
            <h3 className="text-lg font-bold text-white">Human-in-the-Loop Adjudication</h3>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-white">
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4 mt-4 text-sm">
          {errorMsg && (
            <div className="bg-red-950/40 border border-red-500/30 rounded-lg p-2.5 text-xs text-red-300">
              {errorMsg}
            </div>
          )}
          <div>
            <label className="block text-xs font-semibold text-slate-300 mb-1">Human Decision Status</label>
            <select
              value={status}
              onChange={(e) => setStatus(e.target.value as any)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white focus:outline-none focus:border-indigo-500"
            >
              <option value="REVIEWED_ACCEPTED">Reviewed & Accepted (Proceed to Sign)</option>
              <option value="REVIEWED_FLAGGED_FOR_LEGAL">Flagged for Legal Counsel Review</option>
              <option value="REVIEWED_REJECTED">Rejected (Deviations Unacceptable)</option>
              <option value="PENDING_REVIEW">Pending Review</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-300 mb-1">Reviewer Name / Role</label>
            <input
              type="text"
              value={reviewer}
              onChange={(e) => setReviewer(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white focus:outline-none focus:border-indigo-500"
              required
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-300 mb-1">Adjudication Notes & Action Plan</label>
            <textarea
              rows={4}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="e.g. Negotiate security deposit reduction to 2 months and insert 30-day deposit return clause before signing..."
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white focus:outline-none focus:border-indigo-500"
              required
            />
          </div>

          <div className="flex justify-end space-x-3 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 rounded-lg text-slate-400 hover:text-white font-medium"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={loading}
              className="px-5 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-semibold shadow-lg shadow-indigo-600/30"
            >
              {loading ? 'Submitting...' : 'Save Decision'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
