from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field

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

class FindingResponse(FindingBase):
    id: str
    review_id: str
    clause_id: Optional[str] = None
    human_override: bool = False
    human_override_type: Optional[str] = None
    human_override_comment: str = ""
    created_at: datetime
    class Config:
        from_attributes = True

class FindingOverrideRequest(BaseModel):
    override_type: str = Field(..., description="DISMISSED, CONFIRMED, or MODIFIED")
    comment: str = ""
    reviewer_name: str = "Legal Reviewer"

class ExtractedClauseResponse(BaseModel):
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
    class Config:
        from_attributes = True

class SignerSummaryPoint(BaseModel):
    title: str
    category: str
    plain_summary: str
    impact: str # "POSITIVE", "ATTENTION", "RISK"

class HumanReviewUpdateRequest(BaseModel):
    human_status: str = Field(..., description="PENDING_REVIEW, REVIEWED_ACCEPTED, REVIEWED_REJECTED, REVIEWED_FLAGGED_FOR_LEGAL")
    human_notes: str = ""
    reviewed_by: str = "Legal Reviewer"

class HumanReviewLogResponse(BaseModel):
    id: str
    review_id: str
    action: str
    performed_by: str
    details: dict
    timestamp: datetime
    class Config:
        from_attributes = True

class ReviewResponse(BaseModel):
    id: str
    filename: str
    file_type: str
    file_size_bytes: int
    page_count: int
    overall_status: str # "CLEAN", "REVIEW REQUIRED", "HIGH PRIORITY REVIEW"
    total_clauses: int
    match_count: int
    deviation_count: int
    missing_count: int
    high_risk_count: int
    signer_summary: List[SignerSummaryPoint] = Field(default_factory=list)
    human_status: str
    human_notes: str
    reviewed_by: str
    reviewed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    findings: List[FindingResponse] = Field(default_factory=list)
    class Config:
        from_attributes = True

class ReviewListResponse(BaseModel):
    id: str
    filename: str
    file_type: str
    created_at: datetime
    overall_status: str
    human_status: str
    match_count: int
    deviation_count: int
    missing_count: int
    high_risk_count: int
    class Config:
        from_attributes = True

class DashboardMetrics(BaseModel):
    total_reviews: int
    clean_reviews: int
    review_required: int
    high_priority_reviews: int
    total_deviations: int
    total_missing_protections: int
    total_high_risk_findings: int
    recent_reviews: List[ReviewListResponse]
