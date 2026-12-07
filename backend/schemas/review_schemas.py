from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, ConfigDict, Field

class FindingBase(BaseModel):
    finding_type: str = Field(..., description="MATCH, DEVIATION, or MISSING")
    category: str = "General"
    clause_name: str
    severity: str = Field(..., description="LOW, MEDIUM, HIGH, or CRITICAL")
    exact_quote: str = Field(default="", description="Verbatim quote from agreement or empty for MISSING")
    page_number: Optional[int] = None
    line_number: Optional[int] = None
    company_standard: str
    agreement_position: str
    plain_explanation: str
    recommended_action: str
    is_evidence_verified: bool = True
    evidence_match_score: float = 1.0
    verification_note: str = "Verified in document text"
    compliance_level: str = "FULL"
    confidence_score: float = 1.0
    is_ambiguous: bool = False
    ambiguous_phrases: List[Dict[str, str]] = Field(default_factory=list)
    needs_human_review: bool = False

class FindingResponse(FindingBase):
    model_config = ConfigDict(from_attributes=True)
    id: str
    review_id: str
    clause_id: Optional[str] = None
    human_action: str = "PENDING" # "PENDING", "KEEP_AS_FLAGGED", "RESOLVE_DEVIATION", "OVERRIDE_SEVERITY", "DISMISS_FINDING"
    human_override: bool = False
    human_override_type: Optional[str] = None
    human_override_comment: str = ""
    resolved_by: Optional[str] = None
    resolved_at: Optional[datetime] = None
    created_at: datetime

class FindingAdjudicationRequest(BaseModel):
    action: str = Field(..., description="KEEP_AS_FLAGGED, RESOLVE_DEVIATION, OVERRIDE_SEVERITY, DISMISS_FINDING")
    override_severity: Optional[str] = None
    rationale: str = Field(..., description="Written justification from reviewer")
    reviewer_name: str = "Legal Operations Specialist"

class FindingOverrideRequest(BaseModel):
    override_type: str = Field(..., description="DISMISSED, CONFIRMED, MODIFIED")
    comment: str = ""
    reviewer_name: str = "Legal Reviewer"

class ExtractedClauseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    review_id: str
    clause_index: int
    title: str
    category: str
    raw_text: str
    start_page: int
    end_page: int
    start_line: int
    end_line: int

class SignerSummaryPoint(BaseModel):
    title: str
    category: str
    plain_summary: str
    impact: str # "POSITIVE", "ATTENTION", "RISK"

class ComparisonMatrixItem(BaseModel):
    policy_name: str
    category: str
    status: str # "MATCH", "DEVIATION", "MISSING", "PROHIBITED"
    severity: str
    company_standard: str
    agreement_position: str
    exact_quote: str
    page_number: Optional[int] = None
    delta_summary: str

class HumanReviewUpdateRequest(BaseModel):
    human_status: str = Field(..., description="PENDING_REVIEW, REVIEWED_ACCEPTED, REVIEWED_REJECTED, REVIEWED_FLAGGED_FOR_LEGAL")
    human_notes: str = ""
    reviewed_by: str = "Legal Reviewer"

class HumanReviewLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    review_id: str
    finding_id: Optional[str] = None
    action: str
    performed_by: str
    reviewer_role: str = "LEGAL_REVIEWER"
    details: Dict[str, Any]
    timestamp: datetime

class RiskExplanationItem(BaseModel):
    clause_name: str
    category: str
    finding_type: str
    severity: str
    points: int
    reason: str

class ReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    company_id: str = "default_org"
    filename: str
    file_type: str
    file_size_bytes: int
    page_count: int
    extraction_method: str = "native"
    ocr_pages: List[int] = Field(default_factory=list)
    overall_status: str # "CLEAN", "REVIEW REQUIRED", "HIGH PRIORITY REVIEW"
    total_clauses: int
    match_count: int
    deviation_count: int
    missing_count: int
    high_risk_count: int
    risk_score: int = 0
    risk_category: str = "LOW"
    category_scores: Dict[str, int] = Field(default_factory=dict)
    risk_explanation: List[RiskExplanationItem] = Field(default_factory=list)
    signer_summary: List[SignerSummaryPoint] = Field(default_factory=list)
    comparison_matrix: List[ComparisonMatrixItem] = Field(default_factory=list)
    human_status: str
    human_notes: str
    reviewed_by: str
    reviewed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    findings: List[FindingResponse] = Field(default_factory=list)
    audit_logs: List[HumanReviewLogResponse] = Field(default_factory=list)

class ReviewListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    filename: str
    file_type: str
    created_at: datetime
    overall_status: str
    risk_score: int = 0
    risk_category: str = "LOW"
    human_status: str
    match_count: int
    deviation_count: int
    missing_count: int
    high_risk_count: int

class DashboardMetrics(BaseModel):
    total_reviews: int
    clean_reviews: int
    review_required: int
    high_priority_reviews: int
    total_deviations: int
    total_missing_protections: int
    total_high_risk_findings: int
    avg_risk_score: int = 0
    recent_reviews: List[ReviewListResponse]

class VersionDiffItem(BaseModel):
    policy_name: str
    category: str
    v1_status: str
    v2_status: str
    v1_position: str
    v2_position: str
    status_change: str # "RESOLVED", "UNCHANGED", "WORSENED", "NEW_MATCH"
    delta_commentary: str

class ClauseDiffItem(BaseModel):
    clause_title: str
    change_type: str # "ADDED", "REMOVED", "MODIFIED", "UNCHANGED"
    v1_text: str = ""
    v2_text: str = ""
    highlighted_diff: List[Dict[str, str]] = Field(default_factory=list) # [{"op": "equal"|"add"|"del", "text": "..."}]

class LeaseComparisonResponse(BaseModel):
    v1_review: ReviewListResponse
    v2_review: ReviewListResponse
    v1_risk_score: int
    v2_risk_score: int
    risk_score_delta: int
    v1_status: str
    v2_status: str
    resolved_deviations_count: int
    remaining_deviations_count: int
    added_clauses_count: int = 0
    removed_clauses_count: int = 0
    modified_clauses_count: int = 0
    differences: List[VersionDiffItem]
    clause_diffs: List[ClauseDiffItem] = Field(default_factory=list)
    executive_summary: str

class LeaseQuestionRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=500)

class LeaseAnswerCitation(BaseModel):
    clause_title: str
    page_number: Optional[int] = None
    exact_quote: str
    is_verified: bool = True
    relevance_score: float = 1.0

class LeaseQuestionResponse(BaseModel):
    question: str
    answer: str
    citations: List[LeaseAnswerCitation] = Field(default_factory=list)
    confidence: float = 0.0
    grounded: bool = True
