import React, { useEffect, useState } from 'react';
import { Save, CheckCircle2, Plus, Trash2, ShieldAlert } from 'lucide-react';
import {
  getCompanyStandards,
  updatePolicyRule,
  updateRiskWeights,
  createProhibitedTerm,
  updateProhibitedTerm,
  deleteProhibitedTerm,
} from '../api/client';
import { CompanyStandards, PolicyRule, ProhibitedTerm, SeverityLevel, RiskWeightConfig } from '../types';
import { DisclaimerBanner } from '../components/DisclaimerBanner';

export const CompanyStandardsPage: React.FC = () => {
  const [standards, setStandards] = useState<CompanyStandards | null>(null);
  const [loading, setLoading] = useState(true);
  const [savingRuleId, setSavingRuleId] = useState<string | null>(null);
  const [savedSuccess, setSavedSuccess] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [showAddProhibited, setShowAddProhibited] = useState(false);
  const [newTerm, setNewTerm] = useState('');
  const [newDesc, setNewDesc] = useState('');
  const [newSeverity, setNewSeverity] = useState<SeverityLevel>('CRITICAL');

  const fetchStandards = async () => {
    try {
      const data = await getCompanyStandards();
      setStandards(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStandards();
  }, []);

  const flashSaved = (msg: string) => {
    setSavedSuccess(msg);
    setTimeout(() => setSavedSuccess(null), 2500);
  };

  const handleRuleChange = (ruleId: string, field: keyof PolicyRule, value: any) => {
    if (!standards) return;
    setStandards({
      ...standards,
      rules: standards.rules.map((r) => (r.id === ruleId ? { ...r, [field]: value } : r)),
    });
  };

  const handleSaveRule = async (rule: PolicyRule) => {
    setSavingRuleId(rule.id);
    setErrorMsg(null);
    try {
      await updatePolicyRule(rule.id, {
        min_months: rule.min_months,
        max_months: rule.max_months,
        min_days: rule.min_days,
        max_days: rule.max_days,
        max_return_days: rule.max_return_days,
        severity_if_violated: rule.severity_if_violated,
        standard_position_text: rule.standard_position_text,
        description: rule.description,
        is_active: rule.is_active,
      });
      flashSaved('Policy rule updated');
    } catch (err: any) {
      setErrorMsg(err.response?.data?.detail || 'Failed to update policy rule.');
    } finally {
      setSavingRuleId(null);
    }
  };

  const handleWeightChange = (field: keyof RiskWeightConfig, value: number) => {
    if (!standards || !standards.risk_weights) return;
    setStandards({
      ...standards,
      risk_weights: { ...standards.risk_weights, [field]: value },
    });
  };

  const handleSaveWeights = async () => {
    if (!standards?.risk_weights) return;
    setErrorMsg(null);
    try {
      await updateRiskWeights(standards.risk_weights);
      flashSaved('Explainable risk weights saved');
    } catch (err: any) {
      setErrorMsg(err.response?.data?.detail || 'Failed to save risk weights.');
    }
  };

  const handleAddProhibitedTerm = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTerm.trim() || !newDesc.trim()) return;
    try {
      await createProhibitedTerm({
        term: newTerm.trim(),
        description: newDesc.trim(),
        severity: newSeverity,
      });
      setNewTerm('');
      setNewDesc('');
      setNewSeverity('CRITICAL');
      setShowAddProhibited(false);
      await fetchStandards();
      flashSaved('Prohibited term added');
    } catch (err) {
      alert('Failed to add prohibited term');
    }
  };

  const handleToggleProhibited = async (term: ProhibitedTerm) => {
    try {
      await updateProhibitedTerm(term.id, { is_active: !term.is_active });
      await fetchStandards();
      flashSaved(`Prohibited term ${term.is_active ? 'paused' : 'activated'}`);
    } catch (err) {
      alert('Failed to toggle prohibited term');
    }
  };

  const handleDeleteProhibited = async (termId: string) => {
    try {
      await deleteProhibitedTerm(termId);
      await fetchStandards();
      flashSaved('Prohibited term deleted');
    } catch (err) {
      alert('Failed to delete prohibited term');
    }
  };

  if (loading) {
    return <div className="p-8 text-center text-slate-400">Loading company standards...</div>;
  }

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <DisclaimerBanner compact />

      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-white tracking-tight">Company Standard Positions</h1>
          <p className="text-sm text-slate-400 mt-1">
            Configure compliance thresholds, acceptable ranges, and prohibited terms used by the AI engine.
          </p>
        </div>
        {savedSuccess && (
          <span className="flex items-center space-x-1.5 bg-emerald-500/20 text-emerald-300 px-3 py-1 rounded-lg text-xs font-semibold border border-emerald-500/30">
            <CheckCircle2 className="w-4 h-4" />
            <span>{savedSuccess}</span>
          </span>
        )}
      </div>

      {errorMsg && (
        <div className="bg-red-950/40 border border-red-500/30 rounded-xl p-3 text-xs text-red-300">
          {errorMsg}
        </div>
      )}

      {/* Configurable Risk Weights */}
      {standards?.risk_weights && (
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 space-y-4 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-sm font-bold text-white uppercase tracking-wider">
                Configurable Risk Scoring Weights
              </h2>
              <p className="text-xs text-slate-400">
                Customize severity point weights and multipliers used in the 0–100 explainable risk index.
              </p>
            </div>
            <button
              onClick={handleSaveWeights}
              className="flex items-center space-x-1.5 px-3.5 py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-semibold transition-colors"
            >
              <Save className="w-3.5 h-3.5" />
              <span>Save Weights</span>
            </button>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3 text-xs">
            {(
              [
                ['CRITICAL', 'Critical Pts', 1],
                ['HIGH', 'High Pts', 1],
                ['MEDIUM', 'Medium Pts', 1],
                ['LOW', 'Low Pts', 1],
                ['MISSING_MULTIPLIER', 'Missing Mult', 0.1],
                ['PARTIAL_MULTIPLIER', 'Partial Mult', 0.1],
                ['AMBIGUOUS_PENALTY', 'Ambiguity Pts', 1],
              ] as [keyof RiskWeightConfig, string, number][]
            ).map(([key, label, step]) => (
              <div key={key} className="bg-slate-950 border border-slate-800 rounded-xl p-2.5">
                <label className="block text-[11px] text-slate-400 mb-1">{label}</label>
                <input
                  type="number"
                  step={step}
                  value={standards.risk_weights![key]}
                  onChange={(e) => handleWeightChange(key, parseFloat(e.target.value) || 0)}
                  className="w-full bg-slate-900 border border-slate-700 rounded px-2 py-1 text-white font-semibold"
                />
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Rules Grid */}
      <div className="space-y-4">
        <h2 className="text-base font-bold text-white uppercase tracking-wider">Required Compliance Positions</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {standards?.rules.map((rule) => (
            <div key={rule.id} className="bg-slate-900 border border-slate-800 rounded-2xl p-5 space-y-4 shadow-sm">
              <div className="flex items-start justify-between">
                <div>
                  <h3 className="text-base font-bold text-white">{rule.name}</h3>
                  <span className="text-xs text-indigo-400">{rule.category}</span>
                </div>
                <select
                  value={rule.severity_if_violated}
                  onChange={(e) => handleRuleChange(rule.id, 'severity_if_violated', e.target.value)}
                  className="bg-slate-950 border border-slate-700 text-xs text-slate-200 rounded px-2 py-1"
                >
                  <option value="LOW">LOW</option>
                  <option value="MEDIUM">MEDIUM</option>
                  <option value="HIGH">HIGH</option>
                  <option value="CRITICAL">CRITICAL</option>
                </select>
              </div>

              {/* Threshold inputs if applicable */}
              {rule.id === 'RULE_SEC_DEPOSIT' && (
                <div className="grid grid-cols-2 gap-3 bg-slate-950 p-3 rounded-xl border border-slate-800 text-xs">
                  <div>
                    <label className="block text-slate-400 mb-1">Min Deposit (Months)</label>
                    <input
                      type="number"
                      step="0.5"
                      value={rule.min_months || 1}
                      onChange={(e) => handleRuleChange(rule.id, 'min_months', parseFloat(e.target.value))}
                      className="w-full bg-slate-900 border border-slate-700 rounded px-2 py-1 text-white"
                    />
                  </div>
                  <div>
                    <label className="block text-slate-400 mb-1">Max Deposit (Months)</label>
                    <input
                      type="number"
                      step="0.5"
                      value={rule.max_months || 3}
                      onChange={(e) => handleRuleChange(rule.id, 'max_months', parseFloat(e.target.value))}
                      className="w-full bg-slate-900 border border-slate-700 rounded px-2 py-1 text-white"
                    />
                  </div>
                </div>
              )}

              {rule.id === 'RULE_NOTICE_PERIOD' && (
                <div className="grid grid-cols-2 gap-3 bg-slate-950 p-3 rounded-xl border border-slate-800 text-xs">
                  <div>
                    <label className="block text-slate-400 mb-1">Min Notice (Days)</label>
                    <input
                      type="number"
                      value={rule.min_days || 30}
                      onChange={(e) => handleRuleChange(rule.id, 'min_days', parseInt(e.target.value))}
                      className="w-full bg-slate-900 border border-slate-700 rounded px-2 py-1 text-white"
                    />
                  </div>
                  <div>
                    <label className="block text-slate-400 mb-1">Max Notice (Days)</label>
                    <input
                      type="number"
                      value={rule.max_days || 90}
                      onChange={(e) => handleRuleChange(rule.id, 'max_days', parseInt(e.target.value))}
                      className="w-full bg-slate-900 border border-slate-700 rounded px-2 py-1 text-white"
                    />
                  </div>
                </div>
              )}

              {rule.id === 'RULE_DEPOSIT_RETURN' && (
                <div className="bg-slate-950 p-3 rounded-xl border border-slate-800 text-xs">
                  <label className="block text-slate-400 mb-1">Max Return Timeline (Days)</label>
                  <input
                    type="number"
                    value={rule.max_return_days || 30}
                    onChange={(e) => handleRuleChange(rule.id, 'max_return_days', parseInt(e.target.value))}
                    className="w-full bg-slate-900 border border-slate-700 rounded px-2 py-1 text-white"
                  />
                </div>
              )}

              {/* Standard Position Text */}
              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">Standard Position Text</label>
                <textarea
                  rows={2}
                  value={rule.standard_position_text}
                  onChange={(e) => handleRuleChange(rule.id, 'standard_position_text', e.target.value)}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg p-2 text-xs text-slate-200 focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div className="flex justify-end">
                <button
                  onClick={() => handleSaveRule(rule)}
                  disabled={savingRuleId === rule.id}
                  className="flex items-center space-x-1.5 px-3.5 py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-semibold transition-colors"
                >
                  <Save className="w-3.5 h-3.5" />
                  <span>{savingRuleId === rule.id ? 'Saving...' : 'Update Standard'}</span>
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Prohibited Terms Section */}
      <div className="space-y-4 pt-6 border-t border-slate-800">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-red-400 uppercase tracking-wider flex items-center space-x-2">
              <ShieldAlert className="w-4 h-4" />
              <span>Prohibited / Never-Accept Terms</span>
            </h2>
            <p className="text-xs text-slate-400 mt-0.5">
              Custom phrases and clauses added here are actively scanned in every uploaded lease.
            </p>
          </div>
          <button
            onClick={() => setShowAddProhibited(!showAddProhibited)}
            className="flex items-center space-x-1.5 px-3.5 py-2 bg-red-600 hover:bg-red-500 text-white rounded-xl text-xs font-semibold transition-colors"
          >
            <Plus className="w-4 h-4" />
            <span>Add Never-Accept Term</span>
          </button>
        </div>

        {showAddProhibited && (
          <form
            onSubmit={handleAddProhibitedTerm}
            className="bg-slate-900 border border-red-500/40 rounded-2xl p-5 space-y-3"
          >
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              <div className="md:col-span-2">
                <label className="block text-xs font-semibold text-slate-300 mb-1">Prohibited Phrase / Term</label>
                <input
                  type="text"
                  required
                  placeholder="e.g., Binding Arbitration, Automatic Renewal, Confession of Judgment"
                  value={newTerm}
                  onChange={(e) => setNewTerm(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-red-500"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">Severity if Detected</label>
                <select
                  value={newSeverity}
                  onChange={(e) => setNewSeverity(e.target.value as SeverityLevel)}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-xs text-white"
                >
                  <option value="CRITICAL">CRITICAL</option>
                  <option value="HIGH">HIGH</option>
                  <option value="MEDIUM">MEDIUM</option>
                </select>
              </div>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1">Policy Explanation</label>
              <textarea
                rows={2}
                required
                placeholder="Explain why the company never accepts this clause..."
                value={newDesc}
                onChange={(e) => setNewDesc(e.target.value)}
                className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:border-red-500"
              />
            </div>
            <div className="flex justify-end space-x-2">
              <button
                type="button"
                onClick={() => setShowAddProhibited(false)}
                className="px-3 py-1.5 text-xs text-slate-400 hover:text-white"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="px-4 py-1.5 bg-red-600 hover:bg-red-500 text-white rounded-lg text-xs font-bold"
              >
                Save Prohibited Term
              </button>
            </div>
          </form>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {standards?.prohibited_terms.map((term) => (
            <div
              key={term.id}
              className={`bg-slate-900 border rounded-2xl p-5 space-y-3 transition-opacity ${
                term.is_active ? 'border-red-500/30' : 'border-slate-800 opacity-60'
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <h4 className="text-sm font-bold text-white">{term.term}</h4>
                <div className="flex items-center space-x-2 shrink-0">
                  <span className="text-[10px] font-bold px-2 py-0.5 rounded border border-red-500/40 bg-red-500/20 text-red-300">
                    {term.severity}
                  </span>
                  <button
                    onClick={() => handleToggleProhibited(term)}
                    className={`text-[10px] font-semibold px-2 py-0.5 rounded border ${
                      term.is_active
                        ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
                        : 'border-slate-700 bg-slate-800 text-slate-400'
                    }`}
                  >
                    {term.is_active ? 'Active' : 'Paused'}
                  </button>
                  <button
                    onClick={() => handleDeleteProhibited(term.id)}
                    title="Delete prohibited term"
                    className="p-1 text-slate-400 hover:text-red-400 rounded hover:bg-slate-800 transition-colors"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
              <p className="text-xs text-slate-300 leading-relaxed">{term.description}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
