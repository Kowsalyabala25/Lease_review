from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from database import get_db
from models.database_models import Review, PolicyRule, ProhibitedTerm, HumanReviewLog
from services.report_generator import ReportGenerator
from services.policy_engine import PolicyEngine
from services.document_parser import DocumentParser
from services.security import get_active_company_id

router = APIRouter(prefix="/reports", tags=["Reports & Export"])

def _assemble_report_payload(review: Review, db: Session) -> dict:
    rules_db = db.query(PolicyRule).filter(PolicyRule.company_id == review.company_id).all()
    rules = [
        {
            "id": r.id, "name": r.name, "category": r.category,
            "description": r.description, "standard_position_text": r.standard_position_text,
            "is_active": r.is_active
        }
        for r in rules_db
    ]
    prohibited_db = db.query(ProhibitedTerm).filter(ProhibitedTerm.company_id == review.company_id).all()
    prohibited_terms = [
        {"id": p.id, "term": p.term, "description": p.description, "severity": p.severity, "is_active": p.is_active}
        for p in prohibited_db
    ]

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
            "human_action": f.human_action,
            "human_override": f.human_override,
            "human_override_type": f.human_override_type,
            "human_override_comment": f.human_override_comment,
            "resolved_by": f.resolved_by,
            "resolved_at": f.resolved_at.isoformat() if f.resolved_at else None,
        }
        for f in review.findings
    ]

    comparison_matrix = PolicyEngine.generate_comparison_matrix(findings_list, rules, prohibited_terms)
    audit_logs = (
        db.query(HumanReviewLog)
        .filter(HumanReviewLog.review_id == review.id)
        .order_by(HumanReviewLog.timestamp.asc())
        .all()
    )
    audit_trail = [
        {
            "id": log.id,
            "finding_id": log.finding_id,
            "action": log.action,
            "performed_by": log.performed_by,
            "details": log.details,
            "timestamp": log.timestamp.isoformat() if log.timestamp else None,
        }
        for log in audit_logs
    ]

    return {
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
        "extraction_method": review.extraction_method,
        "ocr_pages": review.ocr_pages or [],
        "risk_score": review.risk_score,
        "risk_category": review.risk_category,
        "category_scores": review.category_scores or {},
        "risk_explanation": review.risk_explanation or [],
        "total_clauses": review.total_clauses,
        "match_count": review.match_count,
        "deviation_count": review.deviation_count,
        "missing_count": review.missing_count,
        "high_risk_count": review.high_risk_count,
        "metrics": {
            "total_clauses": review.total_clauses,
            "match_count": review.match_count,
            "deviation_count": review.deviation_count,
            "missing_count": review.missing_count,
            "high_risk_count": review.high_risk_count,
            "risk_score": review.risk_score,
            "risk_category": review.risk_category,
        },
        "signer_summary": review.signer_summary,
        "comparison_matrix": comparison_matrix,
        "findings": findings_list,
        "human_status": review.human_status,
        "human_notes": review.human_notes,
        "reviewed_by": review.reviewed_by,
        "human_adjudication": {
            "human_status": review.human_status,
            "human_notes": review.human_notes,
            "reviewed_by": review.reviewed_by,
            "reviewed_at": review.reviewed_at.isoformat() if review.reviewed_at else None,
        },
        "audit_trail": audit_trail,
    }

@router.get("/{review_id}/json")
def export_json_report(
    review_id: str,
    company_id: str = Depends(get_active_company_id),
    db: Session = Depends(get_db)
):
    review = db.query(Review).filter(Review.id == review_id, Review.company_id == company_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")

    report_payload = _assemble_report_payload(review, db)
    json_str = ReportGenerator.generate_json_report(report_payload)
    safe_name = DocumentParser.sanitize_filename(review.filename)
    return Response(
        content=json_str,
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="Lease_Review_{safe_name}.json"'}
    )

@router.get("/{review_id}/pdf")
def export_pdf_report(
    review_id: str,
    company_id: str = Depends(get_active_company_id),
    db: Session = Depends(get_db)
):
    review = db.query(Review).filter(Review.id == review_id, Review.company_id == company_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")

    report_payload = _assemble_report_payload(review, db)
    pdf_bytes = ReportGenerator.generate_pdf_report(report_payload)
    safe_name = DocumentParser.sanitize_filename(review.filename)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="Lease_Review_{safe_name}.pdf"'}
    )
