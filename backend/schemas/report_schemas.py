from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel
from schemas.review_schemas import FindingResponse, SignerSummaryPoint, ComparisonMatrixItem, HumanReviewLogResponse

class FullReportResponse(BaseModel):
    review_id: str
    filename: str
    file_type: str
    review_date: datetime
    disclaimer: str = (
        "AI REVIEW — HUMAN DECISION REQUIRED. This application is an AI-assisted document review tool. "
        "It flags and explains potential deviations but does not provide legal advice or automatically approve agreements. "
        "Final decisions must be made by a human reviewer."
    )
    overall_status: str
    risk_score: int
    risk_category: str
    category_scores: Dict[str, int]
    metrics: dict
    signer_summary: List[SignerSummaryPoint]
    comparison_matrix: List[ComparisonMatrixItem]
    findings: List[FindingResponse]
    human_adjudication: dict
    audit_trail: List[HumanReviewLogResponse]
