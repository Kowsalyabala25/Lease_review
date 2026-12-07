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
} from '../types';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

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

export const getCompanyStandards = async (): Promise<CompanyStandards> => {
  const response = await api.get<CompanyStandards>('/policies');
  return response.data;
};

export const updatePolicyRule = async (ruleId: string, data: Partial<PolicyRule>): Promise<PolicyRule> => {
  const response = await api.put<PolicyRule>(`/policies/rules/${ruleId}`, data);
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

export const getExportUrl = (reviewId: string, format: 'pdf' | 'json'): string => {
  return `${API_BASE_URL}/reports/${reviewId}/${format}`;
};
