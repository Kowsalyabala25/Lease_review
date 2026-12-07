export type SeverityLevel = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
export type FindingType = 'MATCH' | 'DEVIATION' | 'MISSING';
export type ReviewOverallStatus = 'CLEAN' | 'REVIEW REQUIRED' | 'HIGH PRIORITY REVIEW';
export type HumanStatus = 'PENDING_REVIEW' | 'REVIEWED_ACCEPTED' | 'REVIEWED_REJECTED' | 'REVIEWED_FLAGGED_FOR_LEGAL';
export type HumanFindingAction = 'PENDING' | 'KEEP_AS_FLAGGED' | 'RESOLVE_DEVIATION' | 'OVERRIDE_SEVERITY' | 'DISMISS_FINDING';
export type RiskCategory = 'LOW' | 'MODERATE' | 'ELEVATED' | 'CRITICAL';

export type ComplianceLevel = 'FULL' | 'PARTIAL' | 'NON_COMPLIANT' | 'MISSING';

export interface AmbiguousPhrase {
  phrase: string;
  reason: string;
}

export interface AuthUser {
  id: string;
  email: string;
  full_name: string;
  company_id: string;
  role: 'ADMIN' | 'LEGAL_REVIEWER' | 'VIEWER';
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: AuthUser;
}

export interface RiskExplanationItem {
  clause_name: string;
  category: string;
  finding_type: string;
  severity: string;
  points: number;
  reason: string;
}

export interface RiskWeightConfig {
  CRITICAL: number;
  HIGH: number;
  MEDIUM: number;
  LOW: number;
  MISSING_MULTIPLIER: number;
  PARTIAL_MULTIPLIER: number;
  AMBIGUOUS_PENALTY: number;
}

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
  compliance_level: ComplianceLevel;
  confidence_score: number;
  is_ambiguous: boolean;
  ambiguous_phrases: AmbiguousPhrase[];
  needs_human_review: boolean;
  human_action: HumanFindingAction;
  human_override: boolean;
  human_override_type?: string | null;
  human_override_comment: string;
  resolved_by?: string | null;
  resolved_at?: string | null;
  created_at: string;
}

export interface FindingAdjudicationRequest {
  action: HumanFindingAction;
  override_severity?: SeverityLevel;
  rationale: string;
  reviewer_name: string;
}

export interface ComparisonMatrixItem {
  policy_name: string;
  category: string;
  status: 'MATCH' | 'DEVIATION' | 'MISSING' | 'PROHIBITED';
  severity: SeverityLevel;
  company_standard: string;
  agreement_position: string;
  exact_quote: string;
  page_number?: number | null;
  delta_summary: string;
}

export interface HumanReviewLog {
  id: string;
  review_id: string;
  finding_id?: string | null;
  action: string;
  performed_by: string;
  details: Record<string, any>;
  timestamp: string;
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
  company_id?: string;
  filename: string;
  file_type: string;
  file_size_bytes: number;
  page_count: number;
  extraction_method?: 'native' | 'ocr' | 'hybrid';
  ocr_pages?: number[];
  overall_status: ReviewOverallStatus;
  total_clauses: number;
  match_count: number;
  deviation_count: number;
  missing_count: number;
  high_risk_count: number;
  risk_score: number;
  risk_category: RiskCategory;
  category_scores: Record<string, number>;
  risk_explanation?: RiskExplanationItem[];
  signer_summary: SignerSummaryPoint[];
  comparison_matrix: ComparisonMatrixItem[];
  human_status: HumanStatus;
  human_notes: string;
  reviewed_by: string;
  reviewed_at?: string | null;
  created_at: string;
  updated_at: string;
  findings: Finding[];
  audit_logs: HumanReviewLog[];
}

export interface ReviewListItem {
  id: string;
  filename: string;
  file_type: string;
  created_at: string;
  overall_status: ReviewOverallStatus;
  risk_score: number;
  risk_category: RiskCategory;
  human_status: HumanStatus;
  match_count: number;
  deviation_count: number;
  missing_count: number;
  high_risk_count: number;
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
  risk_weights?: RiskWeightConfig;
  version: string;
}

export interface ClauseDiffSegment {
  op: 'equal' | 'add' | 'del';
  text: string;
}

export interface ClauseDiffItem {
  clause_title: string;
  change_type: 'ADDED' | 'REMOVED' | 'MODIFIED' | 'UNCHANGED';
  v1_text: string;
  v2_text: string;
  highlighted_diff: ClauseDiffSegment[];
}

export interface LeaseAnswerCitation {
  clause_title: string;
  page_number?: number | null;
  exact_quote: string;
  is_verified: boolean;
  relevance_score: number;
}

export interface LeaseQuestionResponse {
  question: string;
  answer: string;
  citations: LeaseAnswerCitation[];
  confidence: number;
  grounded: boolean;
}

export interface EvaluationMetrics {
  dataset_size: number;
  clause_extraction_accuracy: number;
  clause_matching_precision: number;
  clause_matching_recall: number;
  clause_matching_f1: number;
  risk_classification_accuracy: number;
  evidence_verification_rate: number;
  avg_processing_time_ms: number;
}

export interface DashboardMetrics {
  total_reviews: number;
  clean_reviews: number;
  review_required: number;
  high_priority_reviews: number;
  total_deviations: number;
  total_missing_protections: number;
  total_high_risk_findings: number;
  avg_risk_score: number;
  recent_reviews: ReviewListItem[];
}

export interface VersionDiffItem {
  policy_name: string;
  category: string;
  v1_status: string;
  v2_status: string;
  v1_position: string;
  v2_position: string;
  status_change: 'RESOLVED' | 'UNCHANGED' | 'WORSENED' | 'NEW_MATCH';
  delta_commentary: string;
}

export interface LeaseComparisonResponse {
  v1_review: ReviewListItem;
  v2_review: ReviewListItem;
  v1_risk_score: number;
  v2_risk_score: number;
  risk_score_delta: number;
  v1_status: ReviewOverallStatus;
  v2_status: ReviewOverallStatus;
  resolved_deviations_count: number;
  remaining_deviations_count: number;
  added_clauses_count?: number;
  removed_clauses_count?: number;
  modified_clauses_count?: number;
  differences: VersionDiffItem[];
  clause_diffs?: ClauseDiffItem[];
  executive_summary: string;
}
