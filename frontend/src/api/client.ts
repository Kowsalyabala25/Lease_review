import axios from 'axios';
import {
  Review,
  ReviewListItem,
  CompanyStandards,
  DashboardMetrics,
  PolicyRule,
  ProhibitedTerm,
  ExtractedClause,
  Finding,
  FindingAdjudicationRequest,
  HumanReviewLog,
  LeaseComparisonResponse,
  SeverityLevel,
  TokenResponse,
  AuthUser,
  RiskWeightConfig,
  LeaseQuestionResponse,
  EvaluationMetrics,
} from '../types';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api';

const TOKEN_KEY = 'legalops_auth_token';
const USER_KEY = 'legalops_auth_user';

export const getStoredToken = (): string | null => localStorage.getItem(TOKEN_KEY);
export const getStoredUser = (): AuthUser | null => {
  const raw = localStorage.getItem(USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as AuthUser;
  } catch {
    return null;
  }
};

export const setStoredAuth = (tokenResp: TokenResponse): void => {
  localStorage.setItem(TOKEN_KEY, tokenResp.access_token);
  localStorage.setItem(USER_KEY, JSON.stringify(tokenResp.user));
};

export const clearStoredAuth = (): void => {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
};

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use((config) => {
  const token = getStoredToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const registerUser = async (payload: {
  email: string;
  full_name: string;
  password: string;
  company_id: string;
  role: string;
}): Promise<TokenResponse> => {
  const response = await api.post<TokenResponse>('/auth/register', payload);
  setStoredAuth(response.data);
  return response.data;
};

export const loginUser = async (payload: {
  email: string;
  password: string;
}): Promise<TokenResponse> => {
  const response = await api.post<TokenResponse>('/auth/login', payload);
  setStoredAuth(response.data);
  return response.data;
};

export const getHealth = async (): Promise<{
  status: string;
  llm_gemini_configured: boolean;
  llm_openai_configured: boolean;
}> => {
  const response = await api.get('/health');
  return response.data;
};

export const getDashboardMetrics = async (): Promise<DashboardMetrics> => {
  const response = await api.get<DashboardMetrics>('/reviews/dashboard/metrics');
  return response.data;
};

export const listReviews = async (): Promise<ReviewListItem[]> => {
  const response = await api.get<ReviewListItem[]>('/reviews');
  return response.data;
};

export const deleteReview = async (reviewId: string): Promise<void> => {
  await api.delete(`/reviews/${reviewId}`);
};

export const getReview = async (reviewId: string): Promise<Review> => {
  const response = await api.get<Review>(`/reviews/${reviewId}`);
  return response.data;
};

export const getReviewClauses = async (reviewId: string): Promise<ExtractedClause[]> => {
  const response = await api.get<ExtractedClause[]>(`/reviews/${reviewId}/clauses`);
  return response.data;
};

export const fetchDocumentBlobUrl = async (reviewId: string): Promise<string> => {
  const response = await api.get(`/reviews/${reviewId}/document`, { responseType: 'blob' });
  return URL.createObjectURL(response.data);
};

export const uploadLease = async (file: File): Promise<Review> => {
  const formData = new FormData();
  formData.append('file', file);
  const response = await api.post<Review>('/reviews/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return response.data;
};

export const loadSampleLease = async (sampleType: 'demo' | 'clean' = 'demo'): Promise<Review> => {
  const response = await api.post<Review>(`/reviews/load-sample?sample_type=${sampleType}`);
  return response.data;
};

export const adjudicateReview = async (
  reviewId: string,
  payload: { human_status: string; human_notes: string; reviewed_by: string }
): Promise<Review> => {
  const response = await api.post<Review>(`/reviews/${reviewId}/adjudicate`, payload);
  return response.data;
};

export const adjudicateFinding = async (
  reviewId: string,
  findingId: string,
  payload: FindingAdjudicationRequest
): Promise<Finding> => {
  const response = await api.post<Finding>(`/reviews/${reviewId}/findings/${findingId}/adjudicate`, payload);
  return response.data;
};

export const overrideFinding = async (
  reviewId: string,
  findingId: string,
  payload: { override_type: string; comment: string; reviewer_name: string }
): Promise<Finding> => {
  const response = await api.post<Finding>(`/reviews/${reviewId}/findings/${findingId}/override`, payload);
  return response.data;
};

export const getAuditTrail = async (reviewId: string): Promise<HumanReviewLog[]> => {
  const response = await api.get<HumanReviewLog[]>(`/reviews/${reviewId}/audit-trail`);
  return response.data;
};

export const compareLeases = async (v1Id: string, v2Id: string): Promise<LeaseComparisonResponse> => {
  const response = await api.post<LeaseComparisonResponse>(`/reviews/compare?v1_id=${v1Id}&v2_id=${v2Id}`);
  return response.data;
};

export const askLeaseQuestion = async (
  reviewId: string,
  question: string
): Promise<LeaseQuestionResponse> => {
  const response = await api.post<LeaseQuestionResponse>(`/reviews/${reviewId}/ask`, { question });
  return response.data;
};

export const getCompanyStandards = async (): Promise<CompanyStandards> => {
  const response = await api.get<CompanyStandards>('/policies');
  return response.data;
};

export const updatePolicyRule = async (ruleId: string, data: Partial<PolicyRule>): Promise<PolicyRule> => {
  const response = await api.put<PolicyRule>(`/policies/rules/${ruleId}`, data);
  return response.data;
};

export const updateRiskWeights = async (data: RiskWeightConfig): Promise<RiskWeightConfig> => {
  const response = await api.put<RiskWeightConfig>('/policies/risk-weights', data);
  return response.data;
};

export const createProhibitedTerm = async (data: {
  term: string;
  description: string;
  severity: SeverityLevel;
}): Promise<ProhibitedTerm> => {
  const response = await api.post<ProhibitedTerm>('/policies/prohibited-terms', data);
  return response.data;
};

export const updateProhibitedTerm = async (termId: string, data: Partial<ProhibitedTerm>): Promise<ProhibitedTerm> => {
  const response = await api.put<ProhibitedTerm>(`/policies/prohibited-terms/${termId}`, data);
  return response.data;
};

export const deleteProhibitedTerm = async (termId: string): Promise<void> => {
  await api.delete(`/policies/prohibited-terms/${termId}`);
};

export const getEvaluationMetrics = async (): Promise<EvaluationMetrics> => {
  const response = await api.get<EvaluationMetrics>('/evaluation/metrics');
  return response.data;
};

export const downloadReportWithAuth = async (
  reviewId: string,
  format: 'pdf' | 'json',
  filename: string
): Promise<void> => {
  const response = await api.get(`/reports/${reviewId}/${format}`, { responseType: 'blob' });
  const url = URL.createObjectURL(response.data);
  const a = document.createElement('a');
  a.href = url;
  a.download = `Lease_Review_${filename}.${format}`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
};

export const getExportUrl = (reviewId: string, format: 'pdf' | 'json'): string => {
  return `${API_BASE_URL}/reports/${reviewId}/${format}`;
};
