from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel
from schemas.review_schemas import FindingResponse, SignerSummaryPoint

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
    metrics: dict
    signer_summary: List[SignerSummaryPoint]
    findings: List[FindingResponse]
    human_adjudication: dict
