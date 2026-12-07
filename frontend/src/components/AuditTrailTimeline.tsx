import React from 'react';
import { Clock, UserCheck, Cpu, Edit3, ShieldAlert } from 'lucide-react';
import { HumanReviewLog } from '../types';

interface AuditTrailTimelineProps {
  logs: HumanReviewLog[];
}

export const AuditTrailTimeline: React.FC<AuditTrailTimelineProps> = ({ logs }) => {
  return (
    <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm space-y-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-2.5">
          <div className="p-2 rounded-xl bg-purple-500/10 border border-purple-500/20">
            <Clock className="w-5 h-5 text-purple-400" />
          </div>
          <div>
            <h3 className="text-base font-bold text-white">SQLite Audit Trail & Human Adjudication Log</h3>
            <p className="text-xs text-slate-400">
              Immutable ledger of automated AI screening and every human Keep / Resolve / Override decision
            </p>
          </div>
        </div>
        <span className="text-xs text-slate-400">{logs.length} Event(s)</span>
      </div>

      {logs.length === 0 ? (
        <div className="text-xs text-slate-500 py-6 text-center border border-dashed border-slate-800 rounded-xl">
          No audit events logged yet.
        </div>
      ) : (
        <div className="relative pl-6 space-y-4 before:content-[''] before:absolute before:left-2.5 before:top-2 before:bottom-2 before:w-px before:bg-slate-800">
          {logs.map((log) => {
            const isAI = log.action === 'INITIAL_ANALYSIS';
            const isOverall = log.action === 'OVERALL_STATUS_UPDATE';
            const Icon = isAI ? Cpu : isOverall ? UserCheck : Edit3;
            const dotColor = isAI
              ? 'bg-indigo-600 border-indigo-400 text-white'
              : isOverall
              ? 'bg-purple-600 border-purple-400 text-white'
              : 'bg-amber-600 border-amber-400 text-white';

            return (
              <div key={log.id} className="relative bg-slate-950/70 border border-slate-800 rounded-xl p-3.5 text-xs">
                <div
                  className={`absolute -left-[22px] top-4 w-5 h-5 rounded-full border flex items-center justify-center ${dotColor}`}
                >
                  <Icon className="w-3 h-3" />
                </div>

                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center space-x-2">
                    <span className="font-bold text-white">{log.action.replace(/_/g, ' ')}</span>
                    <span className="text-slate-500">by</span>
                    <span className="text-indigo-300 font-semibold">{log.performed_by}</span>
                  </div>
                  <span className="text-[11px] text-slate-500">
                    {new Date(log.timestamp).toLocaleString()}
                  </span>
                </div>

                {log.details && Object.keys(log.details).length > 0 && (
                  <div className="mt-2 bg-slate-900/90 border border-slate-800/80 rounded-lg p-2.5 text-[11px] text-slate-300 space-y-1">
                    {log.details.clause_name && (
                      <div>
                        <span className="text-slate-400 font-semibold">Clause:</span> {log.details.clause_name}
                      </div>
                    )}
                    {log.details.new_action && (
                      <div>
                        <span className="text-slate-400 font-semibold">Action:</span>{' '}
                        <span className="text-amber-300 font-semibold">{log.details.old_action || 'PENDING'}</span>{' '}
                        → <span className="text-emerald-300 font-semibold">{log.details.new_action}</span>
                      </div>
                    )}
                    {log.details.new_status && (
                      <div>
                        <span className="text-slate-400 font-semibold">Decision:</span>{' '}
                        <span className="text-slate-400">{log.details.old_status}</span> →{' '}
                        <span className="text-purple-300 font-bold">{log.details.new_status}</span>
                      </div>
                    )}
                    {log.details.rationale && (
                      <div>
                        <span className="text-slate-400 font-semibold">Rationale:</span> "{log.details.rationale}"
                      </div>
                    )}
                    {log.details.notes && (
                      <div>
                        <span className="text-slate-400 font-semibold">Notes:</span> "{log.details.notes}"
                      </div>
                    )}
                    {log.details.risk_score !== undefined && (
                      <div>
                        <span className="text-slate-400 font-semibold">Initial Risk Score:</span>{' '}
                        {log.details.risk_score}/100 ({log.details.status})
                      </div>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
