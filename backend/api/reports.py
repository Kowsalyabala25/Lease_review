from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from database import get_db
from models.database_models import Review
from services.report_generator import ReportGenerator
from schemas.report_schemas import FullReportResponse

router = APIRouter(prefix="/reports", tags=["Reports & Export"])

@router.get("/{review_id}/json")
def export_json_report(review_id: str, db: Session = Depends(get_db)):
    review = db.query(Review).filter(Review.id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    
    findings_list = [
        {
            "id": f.id,
            "finding_type": f.finding_type,
            "category": f.category,
            "clause_name": f.clause_name,
            "severity": f.severity,
            "exact_quote": f.exact_quote,
            "page_number": f.page_number,
            "line_number": f.line_number,
            "company_standard": f.company_standard,
            "agreement_position": f.agreement_position,
            "plain_explanation": f.plain_explanation,
            "recommended_action": f.recommended_action,
            "is_evidence_verified": f.is_evidence_verified,
            "evidence_match_score": f.evidence_match_score,
            "verification_note": f.verification_note,
            "human_override": f.human_override,
            "human_override_type": f.human_override_type,
            "human_override_comment": f.human_override_comment
        }
        for f in review.findings
    ]

    report_payload = {
        "review_id": review.id,
        "filename": review.filename,
        "file_type": review.file_type,
        "file_size_bytes": review.file_size_bytes,
        "page_count": review.page_count,
        "review_date": review.created_at.isoformat(),
        "disclaimer": (
            "AI REVIEW — HUMAN DECISION REQUIRED. This application is an AI-assisted document review tool. "
            "It flags and explains potential deviations but does not provide legal advice or automatically approve agreements. "
            "Final decisions must be made by a human reviewer."
        ),
        "overall_status": review.overall_status,
        "metrics": {
            "total_clauses": review.total_clauses,
            "match_count": review.match_count,
            "deviation_count": review.deviation_count,
            "missing_count": review.missing_count,
            "high_risk_count": review.high_risk_count
        },
        "signer_summary": review.signer_summary,
        "findings": findings_list,
        "human_adjudication": {
            "human_status": review.human_status,
            "human_notes": review.human_notes,
            "reviewed_by": review.reviewed_by,
            "reviewed_at": review.reviewed_at.isoformat() if review.reviewed_at else None
        }
    }

    json_str = ReportGenerator.generate_json_report(report_payload)
    return Response(
        content=json_str,
        media_type="application/json",
        headers={"Content-Disposition": f"attachment; filename=Lease_Review_{review.filename}.json"}
    )

@router.get("/{review_id}/pdf")
def export_pdf_report(review_id: str, db: Session = Depends(get_db)):
    review = db.query(Review).filter(Review.id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    
    findings_list = [
        {
            "id": f.id,
            "finding_type": f.finding_type,
            "category": f.category,
            "clause_name": f.clause_name,
            "severity": f.severity,
            "exact_quote": f.exact_quote,
            "page_number": f.page_number,
            "line_number": f.line_number,
            "company_standard": f.company_standard,
            "agreement_position": f.agreement_position,
            "plain_explanation": f.plain_explanation,
            "recommended_action": f.recommended_action,
            "is_evidence_verified": f.is_evidence_verified
        }
        for f in review.findings
    ]

    report_payload = {
        "review_id": review.id,
        "filename": review.filename,
        "file_type": review.file_type,
        "overall_status": review.overall_status,
        "total_clauses": review.total_clauses,
        "match_count": review.match_count,
        "deviation_count": review.deviation_count,
        "missing_count": review.missing_count,
        "high_risk_count": review.high_risk_count,
        "signer_summary": review.signer_summary,
        "findings": findings_list,
        "human_status": review.human_status,
        "human_notes": review.human_notes,
        "reviewed_by": review.reviewed_by
    }

    pdf_bytes = ReportGenerator.generate_pdf_report(report_payload)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=Lease_Review_{review.filename}.pdf"}
    )
