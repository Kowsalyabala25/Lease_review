import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { FileText, Search, Trash2 } from 'lucide-react';
import { listReviews, deleteReview, getExportUrl } from '../api/client';
import { ReviewListItem } from '../types';
import { StatusBadge } from '../components/StatusBadge';
import { DisclaimerBanner } from '../components/DisclaimerBanner';

export const HistoryPage: React.FC = () => {
  const [reviews, setReviews] = useState<ReviewListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');

  useEffect(() => {
    const fetch = async () => {
      try {
        const data = await listReviews();
        setReviews(data);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    fetch();
  }, []);

  const handleDelete = async (id: string, filename: string) => {
    if (!window.confirm(`Delete review for "${filename}"?`)) return;
    try {
      await deleteReview(id);
      setReviews((prev) => prev.filter((r) => r.id !== id));
    } catch (err) {
      alert('Failed to delete review.');
    }
  };

  const filtered = reviews.filter((r) =>
    r.filename.toLowerCase().includes(searchTerm.toLowerCase()) ||
    r.overall_status.toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <DisclaimerBanner compact />

      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-white tracking-tight">Review Audit History</h1>
          <p className="text-sm text-slate-400 mt-1">
            Complete record of previously reviewed lease documents and adjudications.
          </p>
        </div>

        {/* Search Bar */}
        <div className="relative w-full sm:w-72">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
          <input
            type="text"
            placeholder="Search agreement filename..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full bg-slate-900 border border-slate-700 rounded-xl pl-9 pr-4 py-2 text-xs text-slate-200 focus:outline-none focus:border-indigo-500"
          />
        </div>
      </div>

      {/* Table */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl shadow-sm overflow-hidden">
        {loading ? (
          <div className="p-12 text-center text-slate-400">Loading audit history...</div>
        ) : filtered.length === 0 ? (
          <div className="p-12 text-center text-slate-400">No matching reviews found.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-xs text-slate-400 uppercase bg-slate-950/60 border-b border-slate-800">
                <tr>
                  <th className="px-5 py-3.5">Agreement Name</th>
                  <th className="px-5 py-3.5">Review Date</th>
                  <th className="px-5 py-3.5">AI Status</th>
                  <th className="px-5 py-3.5">Risk Score</th>
                  <th className="px-5 py-3.5">Findings Breakdown</th>
                  <th className="px-5 py-3.5">Human Decision</th>
                  <th className="px-5 py-3.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {filtered.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-800/40 transition-colors">
                    <td className="px-5 py-4 font-medium text-white flex items-center space-x-2.5">
                      <FileText className="w-4 h-4 text-indigo-400 shrink-0" />
                      <span className="truncate max-w-xs">{r.filename}</span>
                    </td>
                    <td className="px-5 py-4 text-xs text-slate-400">
                      {new Date(r.created_at).toLocaleDateString()}
                    </td>
                    <td className="px-5 py-4">
                      <StatusBadge status={r.overall_status} size="sm" />
                    </td>
                    <td className="px-5 py-4 font-bold text-xs">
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
                    <td className="px-5 py-4 text-xs text-slate-300">
                      <span className="text-emerald-400 font-semibold">{r.match_count}</span> M /{' '}
                      <span className="text-red-400 font-semibold">{r.deviation_count}</span> D /{' '}
                      <span className="text-amber-400 font-semibold">{r.missing_count}</span> Miss
                    </td>
                    <td className="px-5 py-4">
                      <StatusBadge status={r.human_status} size="sm" />
                    </td>
                    <td className="px-5 py-4 text-right space-x-2">
                      <Link
                        to={`/reviews/${r.id}`}
                        className="text-xs font-semibold text-indigo-400 hover:text-indigo-300 px-3 py-1.5 rounded-lg bg-indigo-500/10 hover:bg-indigo-500/20"
                      >
                        View Report
                      </Link>
                      <a
                        href={getExportUrl(r.id, 'pdf')}
                        target="_blank"
                        rel="noreferrer"
                        className="text-xs font-semibold text-slate-300 hover:text-white px-2 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700"
                        title="Download PDF"
                      >
                        PDF
                      </a>
                      <button
                        onClick={() => handleDelete(r.id, r.filename)}
                        className="text-xs text-slate-400 hover:text-red-400 p-1.5 rounded-lg hover:bg-slate-800 transition-colors align-middle"
                        title="Delete review"
                      >
                        <Trash2 className="w-3.5 h-3.5 inline" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
