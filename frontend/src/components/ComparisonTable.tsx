import React from 'react';
import { CheckCircle2, AlertCircle, HelpCircle, Ban, FileSearch } from 'lucide-react';
import { ComparisonMatrixItem } from '../types';
import { SeverityBadge } from './SeverityBadge';

interface ComparisonTableProps {
  matrix: ComparisonMatrixItem[];
}

export const ComparisonTable: React.FC<ComparisonTableProps> = ({ matrix }) => {
  if (!matrix || matrix.length === 0) {
    return (
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 text-center text-xs text-slate-400">
        No policy comparison matrix available for this review.
      </div>
    );
  }

  const renderStatus = (status: ComparisonMatrixItem['status']) => {
    switch (status) {
      case 'MATCH':
        return (
          <span className="inline-flex items-center space-x-1 text-[11px] font-bold text-emerald-400 bg-emerald-500/10 border border-emerald-500/25 px-2 py-0.5 rounded">
            <CheckCircle2 className="w-3 h-3" />
            <span>MATCH</span>
          </span>
        );
      case 'MISSING':
        return (
          <span className="inline-flex items-center space-x-1 text-[11px] font-bold text-amber-400 bg-amber-500/10 border border-amber-500/25 px-2 py-0.5 rounded">
            <HelpCircle className="w-3 h-3" />
            <span>MISSING</span>
          </span>
        );
      case 'PROHIBITED':
        return (
          <span className="inline-flex items-center space-x-1 text-[11px] font-bold text-rose-300 bg-rose-500/20 border border-rose-500/40 px-2 py-0.5 rounded">
            <Ban className="w-3 h-3" />
            <span>PROHIBITED</span>
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center space-x-1 text-[11px] font-bold text-red-400 bg-red-500/10 border border-red-500/25 px-2 py-0.5 rounded">
            <AlertCircle className="w-3 h-3" />
            <span>DEVIATION</span>
          </span>
        );
    }
  };

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-2xl overflow-hidden shadow-sm">
      <div className="p-5 border-b border-slate-800 flex items-center justify-between">
        <div className="flex items-center space-x-2.5">
          <div className="p-2 rounded-xl bg-indigo-500/10 border border-indigo-500/20">
            <FileSearch className="w-5 h-5 text-indigo-400" />
          </div>
          <div>
            <h3 className="text-base font-bold text-white">Company Standard vs. Agreement Comparison Matrix</h3>
            <p className="text-xs text-slate-400">
              Side-by-side policy alignment across corporate rules and prohibited terms
            </p>
          </div>
        </div>
        <span className="text-xs text-slate-400">{matrix.length} Policies Evaluated</span>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="bg-slate-950/70 text-slate-400 uppercase border-b border-slate-800">
            <tr>
              <th className="px-4 py-3">Policy Requirement</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Severity</th>
              <th className="px-4 py-3">Company Standard</th>
              <th className="px-4 py-3">Agreement Position & Evidence</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/80">
            {matrix.map((item, idx) => (
              <tr key={`${item.policy_name}-${idx}`} className="hover:bg-slate-800/30 transition-colors align-top">
                <td className="px-4 py-3.5">
                  <div className="font-bold text-white">{item.policy_name}</div>
                  <div className="text-[11px] text-slate-400 mt-0.5">{item.category}</div>
                </td>
                <td className="px-4 py-3.5 whitespace-nowrap">{renderStatus(item.status)}</td>
                <td className="px-4 py-3.5 whitespace-nowrap">
                  <SeverityBadge severity={item.severity} />
                </td>
                <td className="px-4 py-3.5 text-slate-300 max-w-xs leading-relaxed">
                  {item.company_standard}
                </td>
                <td className="px-4 py-3.5 max-w-md space-y-1.5">
                  <p className="text-slate-200 font-medium leading-relaxed">{item.agreement_position}</p>
                  {item.exact_quote ? (
                    <p className="text-[11px] font-mono text-teal-300 bg-slate-950/80 border border-slate-800 rounded px-2 py-1">
                      "{item.exact_quote}"
                      {item.page_number ? ` (Page ${item.page_number})` : ''}
                    </p>
                  ) : item.status === 'MISSING' ? (
                    <span className="inline-block text-[11px] text-amber-300 italic">
                      No clause found (Silence treated as finding)
                    </span>
                  ) : null}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
