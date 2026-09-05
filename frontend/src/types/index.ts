export type SeverityLevel = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
export type FindingType = 'MATCH' | 'DEVIATION' | 'MISSING';
export type ReviewOverallStatus = 'CLEAN' | 'REVIEW REQUIRED' | 'HIGH PRIORITY REVIEW';
export type HumanStatus = 'PENDING_REVIEW' | 'REVIEWED_ACCEPTED' | 'REVIEWED_REJECTED' | 'REVIEWED_FLAGGED_FOR_LEGAL';

export interface Finding {
  id: string;
  review_id: string;
  clause_id?: string | null;
  finding_type: FindingType;
  category: string;
  clause_name: string;
  severity: SeverityLevel;
  exact_quote: string;
  page_number?: number | null;
  line_number?: number | null;
  company_standard: string;
  agreement_position: string;
  plain_explanation: string;
  recommended_action: string;
  is_evidence_verified: boolean;
  evidence_match_score: number;
  verification_note: string;
  human_override: boolean;
  human_override_type?: string | null;
  human_override_comment: string;
  created_at: string;
}

export interface SignerSummaryPoint {
  title: string;
  category: string;
  plain_summary: string;
  impact: 'POSITIVE' | 'ATTENTION' | 'RISK';
}

export interface ExtractedClause {
  id: string;
  review_id: string;
  clause_index: number;
  title: string;
  category: string;
  raw_text: string;
  start_page: number;
  end_page: number;
  start_line: number;
  end_line: number;
}

export interface Review {
  id: string;
  filename: string;
  file_type: string;
  file_size_bytes: number;
  page_count: number;
  overall_status: ReviewOverallStatus;
  total_clauses: number;
  match_count: number;
  deviation_count: number;
  missing_count: number;
  high_risk_count: number;
  signer_summary: SignerSummaryPoint[];
  human_status: HumanStatus;
  human_notes: string;
  reviewed_by: string;
  reviewed_at?: string | null;
  created_at: string;
  updated_at: string;
  findings: Finding[];
}

export interface PolicyRule {
  id: string;
  category: string;
  name: string;
  description: string;
  min_months?: number | null;
  max_months?: number | null;
  min_days?: number | null;
  max_days?: number | null;
  max_return_days?: number | null;
  min_cure_days?: number | null;
  severity_if_violated: SeverityLevel;
  required: boolean;
  prohibited_conditions: string[];
  standard_position_text: string;
  is_active: boolean;
  updated_at?: string;
}

export interface ProhibitedTerm {
  id: string;
  term: string;
  description: string;
  severity: SeverityLevel;
  is_active: boolean;
  updated_at?: string;
}

export interface CompanyStandards {
  rules: PolicyRule[];
  prohibited_terms: ProhibitedTerm[];
  version: string;
}

export interface DashboardMetrics {
  total_reviews: number;
  clean_reviews: number;
  review_required: number;
  high_priority_reviews: number;
  total_deviations: number;
  total_missing_protections: number;
  total_high_risk_findings: number;
  recent_reviews: Review[];
}
