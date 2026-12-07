import React, { useState } from 'react';
import { MessageSquareText, Send, ShieldCheck, BookOpen } from 'lucide-react';
import { askLeaseQuestion } from '../api/client';
import { LeaseQuestionResponse } from '../types';

interface LeaseQAPanelProps {
  reviewId: string;
}

const SUGGESTED_QUESTIONS = [
  'What is the security deposit amount and return timeline?',
  'What notice period is required for termination?',
  'Who is responsible for roof and structural maintenance?',
  'Can the landlord increase rent unilaterally?',
];

export const LeaseQAPanel: React.FC<LeaseQAPanelProps> = ({ reviewId }) => {
  const [question, setQuestion] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [history, setHistory] = useState<LeaseQuestionResponse[]>([]);

  const handleAsk = async (qText: string) => {
    const clean = qText.trim();
    if (clean.length < 3) return;
    setLoading(true);
    setError(null);
    try {
      const resp = await askLeaseQuestion(reviewId, clean);
      setHistory((prev) => [resp, ...prev]);
      setQuestion('');
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to answer question from lease.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm space-y-5">
      <div className="flex items-center space-x-2.5">
        <div className="p-2 rounded-xl bg-indigo-500/10 border border-indigo-500/20">
          <MessageSquareText className="w-5 h-5 text-indigo-400" />
        </div>
        <div>
          <h3 className="text-base font-bold text-white">Grounded Lease Q&A Assistant</h3>
          <p className="text-xs text-slate-400">
            Ask questions about this lease — every answer cites verified verbatim quotes and exact page numbers.
          </p>
        </div>
      </div>

      {/* Quick Prompt Chips */}
      <div className="flex flex-wrap gap-2">
        {SUGGESTED_QUESTIONS.map((sq) => (
          <button
            key={sq}
            type="button"
            disabled={loading}
            onClick={() => handleAsk(sq)}
            className="text-[11px] bg-slate-950 hover:bg-slate-800 text-slate-300 border border-slate-800 px-3 py-1.5 rounded-full transition-colors"
          >
            {sq}
          </button>
        ))}
      </div>

      {/* Ask Form */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          handleAsk(question);
        }}
        className="flex flex-col sm:flex-row gap-2"
      >
        <input
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask any question about rent, deposits, maintenance, notice, or liabilities..."
          className="flex-1 bg-slate-950 border border-slate-700 rounded-xl px-4 py-2.5 text-xs text-white focus:outline-none focus:border-indigo-500"
        />
        <button
          type="submit"
          disabled={loading || question.trim().length < 3}
          className="inline-flex items-center justify-center space-x-1.5 px-5 py-2.5 bg-indigo-600 hover:bg-indigo-500 disabled:bg-slate-800 disabled:text-slate-500 text-white rounded-xl text-xs font-bold transition-colors"
        >
          <Send className="w-3.5 h-3.5" />
          <span>{loading ? 'Searching...' : 'Ask Lease'}</span>
        </button>
      </form>

      {error && (
        <div className="bg-red-950/40 border border-red-500/30 rounded-xl p-3 text-xs text-red-300">
          {error}
        </div>
      )}

      {/* Grounded Answers */}
      <div className="space-y-4">
        {history.map((item, idx) => (
          <div key={idx} className="bg-slate-950/70 border border-slate-800 rounded-xl p-4 space-y-3 text-xs">
            <div className="flex items-center justify-between gap-2">
              <span className="font-bold text-indigo-300">Q: {item.question}</span>
              <span className="text-[11px] text-emerald-400 bg-emerald-500/10 border border-emerald-500/25 px-2 py-0.5 rounded">
                Confidence: {Math.round(item.confidence * 100)}%
              </span>
            </div>

            <p className="text-slate-200 leading-relaxed">{item.answer}</p>

            {item.citations.length > 0 && (
              <div className="space-y-2 pt-2 border-t border-slate-800/80">
                <span className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider block">
                  Verified Agreement Citations
                </span>
                {item.citations.map((cit, cIdx) => (
                  <div key={cIdx} className="bg-slate-900 border border-slate-800 rounded-lg p-2.5 space-y-1">
                    <div className="flex items-center justify-between text-[11px]">
                      <span className="font-bold text-white flex items-center space-x-1">
                        <BookOpen className="w-3 h-3 text-indigo-400" />
                        <span>{cit.clause_title}</span>
                      </span>
                      <span className="text-teal-300 font-semibold">Page {cit.page_number ?? 'N/A'}</span>
                    </div>
                    <p className="font-mono text-teal-300 text-[11px]">"{cit.exact_quote}"</p>
                    <div className="flex items-center space-x-1 text-[10px] text-emerald-400">
                      <ShieldCheck className="w-3 h-3" />
                      <span>Quote verified verbatim in source document</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};
