import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { UploadCloud, FileText, CheckCircle2, AlertTriangle, ShieldCheck, Zap, Cpu } from 'lucide-react';
import { uploadLease, loadSampleLease, getHealth } from '../api/client';
import { DisclaimerBanner } from '../components/DisclaimerBanner';

export const NewReviewPage: React.FC = () => {
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [progressStep, setProgressStep] = useState<string>('');
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [llmStatus, setLlmStatus] = useState<{ gemini: boolean; openai: boolean } | null>(null);
  const navigate = useNavigate();

  useEffect(() => {
    getHealth()
      .then((h) => setLlmStatus({ gemini: h.llm_gemini_configured, openai: h.llm_openai_configured }))
      .catch(() => {});
  }, []);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0]);
    }
  };

  const handleUploadSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;

    setLoading(true);
    setErrorMsg(null);
    setProgressStep('Extracting document text & running OCR if scanned...');
    
    try {
      setTimeout(() => setProgressStep('Segmenting multi-page clauses & semantic matching...'), 800);
      setTimeout(() => setProgressStep('Computing explainable risk score & policy matrix...'), 1600);
      setTimeout(() => setProgressStep('Validating evidence quotes & exact page numbers...'), 2400);

      const review = await uploadLease(file);
      navigate(`/reviews/${review.id}`);
    } catch (err: any) {
      setErrorMsg(err.response?.data?.detail || 'Failed to analyze lease document.');
      setLoading(false);
    }
  };

  const handleSampleClick = async (sampleType: 'demo' | 'clean') => {
    setLoading(true);
    setErrorMsg(null);
    setProgressStep('Loading test sample lease agreement...');
    try {
      const review = await loadSampleLease(sampleType);
      navigate(`/reviews/${review.id}`);
    } catch (err: any) {
      setErrorMsg(err.response?.data?.detail || 'Failed to load sample.');
      setLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      <DisclaimerBanner />

      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-white tracking-tight">New Lease Agreement Review</h1>
          <p className="text-sm text-slate-400 mt-1">
            Upload any PDF or DOCX commercial or residential lease agreement for clause-by-clause analysis.
          </p>
        </div>

        {llmStatus && (
          <div
            className={`inline-flex items-center space-x-2 px-3 py-1.5 rounded-xl border text-xs font-semibold shrink-0 ${
              llmStatus.gemini || llmStatus.openai
                ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300'
                : 'bg-amber-500/10 border-amber-500/30 text-amber-300'
            }`}
          >
            <Cpu className="w-3.5 h-3.5" />
            <span>
              {llmStatus.gemini
                ? 'Live Gemini GenAI Active'
                : llmStatus.openai
                ? 'Live OpenAI GenAI Active'
                : 'No LLM API Key in backend/.env (Rule Fallback)'}
            </span>
          </div>
        )}
      </div>

      {/* Main Upload Box */}
      {errorMsg && (
        <div className="bg-red-950/40 border border-red-500/30 rounded-xl p-3 text-xs text-red-300">
          {errorMsg}
        </div>
      )}

      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-8 shadow-xl">
        <form onSubmit={handleUploadSubmit} className="space-y-6">
          <div className="border-2 border-dashed border-slate-700 hover:border-indigo-500/60 transition-colors rounded-2xl p-8 text-center bg-slate-950/40">
            <UploadCloud className="w-12 h-12 text-indigo-400 mx-auto mb-3" />
            <h3 className="text-base font-semibold text-white mb-1">
              Drag and drop your lease agreement
            </h3>
            <p className="text-xs text-slate-400 mb-4">Supports PDF (.pdf) and Microsoft Word (.docx)</p>

            <label className="cursor-pointer inline-flex items-center space-x-2 px-5 py-2.5 bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl text-sm font-semibold shadow-lg shadow-indigo-600/30 transition-all">
              <span>Browse File</span>
              <input
                type="file"
                accept=".pdf,.docx,.doc,.txt"
                onChange={handleFileChange}
                className="hidden"
                disabled={loading}
              />
            </label>

            {file && (
              <div className="mt-4 p-3 bg-slate-900 border border-slate-800 rounded-xl inline-flex items-center space-x-3 text-left">
                <FileText className="w-6 h-6 text-indigo-400 shrink-0" />
                <div>
                  <p className="text-sm font-semibold text-white truncate max-w-xs">{file.name}</p>
                  <p className="text-xs text-slate-400">{(file.size / 1024).toFixed(1)} KB</p>
                </div>
              </div>
            )}
          </div>

          {loading ? (
            <div className="bg-slate-950 p-5 rounded-xl border border-indigo-500/30 space-y-3 animate-pulse">
              <div className="flex items-center space-x-3 text-indigo-400 text-sm font-semibold">
                <ShieldCheck className="w-5 h-5 animate-spin" />
                <span>{progressStep}</span>
              </div>
              <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden">
                <div className="bg-indigo-500 h-full rounded-full animate-progress" style={{ width: '85%' }}></div>
              </div>
              <p className="text-[11px] text-slate-400">Verifying evidence grounding verbatim in original document...</p>
            </div>
          ) : (
            <button
              type="submit"
              disabled={!file || loading}
              className={`w-full py-3.5 rounded-xl text-sm font-bold text-white transition-all shadow-lg ${
                file
                  ? 'bg-indigo-600 hover:bg-indigo-500 shadow-indigo-600/30 cursor-pointer'
                  : 'bg-slate-800 text-slate-500 cursor-not-allowed'
              }`}
            >
              Analyze Lease Agreement
            </button>
          )}
        </form>

        {/* Preset Sample Section */}
        <div className="mt-8 pt-6 border-t border-slate-800">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-bold text-slate-300 uppercase tracking-wider flex items-center space-x-1.5">
              <Zap className="w-3.5 h-3.5 text-amber-400" />
              <span>Or Test With Pre-Loaded Sample Agreements</span>
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <button
              onClick={() => handleSampleClick('demo')}
              disabled={loading}
              className="p-4 rounded-xl border border-amber-500/30 bg-amber-950/10 hover:bg-amber-950/20 text-left transition-colors flex items-start space-x-3"
            >
              <AlertTriangle className="w-5 h-5 text-amber-400 shrink-0 mt-0.5" />
              <div>
                <p className="text-sm font-bold text-white">Sample High-Risk Lease (DOCX)</p>
                <p className="text-xs text-slate-400 mt-0.5">
                  Contains: 5-month deposit deviation, 15-day notice deviation, unilateral rent hike prohibited term, and missing deposit return timeline.
                </p>
              </div>
            </button>

            <button
              onClick={() => handleSampleClick('clean')}
              disabled={loading}
              className="p-4 rounded-xl border border-emerald-500/30 bg-emerald-950/10 hover:bg-emerald-950/20 text-left transition-colors flex items-start space-x-3"
            >
              <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0 mt-0.5" />
              <div>
                <p className="text-sm font-bold text-white">Fully Compliant Lease (PDF)</p>
                <p className="text-xs text-slate-400 mt-0.5">
                  Demonstrates a 100% compliant agreement with matching clauses and zero deviations (Returns CLEAN status).
                </p>
              </div>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
