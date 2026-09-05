import axios from 'axios';
import { Review, CompanyStandards, DashboardMetrics, PolicyRule, ProhibitedTerm, ExtractedClause, Finding } from '../types';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const getDashboardMetrics = async (): Promise<DashboardMetrics> => {
  const response = await api.get<DashboardMetrics>('/reviews/dashboard/metrics');
  return response.data;
};

export const listReviews = async (): Promise<Review[]> => {
  const response = await api.get<Review[]>('/reviews');
  return response.data;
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

export const overrideFinding = async (
  reviewId: string,
  findingId: string,
  payload: { override_type: string; comment: string; reviewer_name: string }
): Promise<Finding> => {
  const response = await api.post<Finding>(`/reviews/${reviewId}/findings/${findingId}/override`, payload);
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

export const updateProhibitedTerm = async (termId: string, data: Partial<ProhibitedTerm>): Promise<ProhibitedTerm> => {
  const response = await api.put<ProhibitedTerm>(`/policies/prohibited-terms/${termId}`, data);
  return response.data;
};

export const getExportUrl = (reviewId: string, format: 'pdf' | 'json'): string => {
  return `${API_BASE_URL}/reports/${reviewId}/${format}`;
};
