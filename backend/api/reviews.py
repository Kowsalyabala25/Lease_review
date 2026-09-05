import uuid
import shutil
from datetime import datetime
from typing import List, Optional
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from database import get_db
from models.database_models import Review, ExtractedClause, Finding, PolicyRule, ProhibitedTerm, HumanReviewLog
from schemas.review_schemas import (
    ReviewResponse, ReviewListResponse, DashboardMetrics,
    HumanReviewUpdateRequest, FindingOverrideRequest, FindingResponse, ExtractedClauseResponse
)
from services.document_parser import DocumentParser
from services.clause_splitter import ClauseSplitter
from services.llm_service import LLMService
from api.policies import init_default_policies_if_empty
from config import settings

router = APIRouter(prefix="/reviews", tags=["Lease Reviews"])

@router.get("/dashboard/metrics", response_model=DashboardMetrics)
def get_dashboard_metrics(db: Session = Depends(get_db)):
    reviews = db.query(Review).order_by(Review.created_at.desc()).all()
    total_reviews = len(reviews)
    clean_reviews = sum(1 for r in reviews if r.overall_status == "CLEAN")
    review_req = sum(1 for r in reviews if r.overall_status == "REVIEW REQUIRED")
    high_prio = sum(1 for r in reviews if r.overall_status == "HIGH PRIORITY REVIEW")
    
    tot_deviations = sum(r.deviation_count for r in reviews)
    tot_missing = sum(r.missing_count for r in reviews)
    tot_high_risk = sum(r.high_risk_count for r in reviews)
    
    return {
        "total_reviews": total_reviews,
        "clean_reviews": clean_reviews,
        "review_required": review_req,
        "high_priority_reviews": high_prio,
        "total_deviations": tot_deviations,
        "total_missing_protections": tot_missing,
        "total_high_risk_findings": tot_high_risk,
        "recent_reviews": reviews[:10]
    }

@router.get("", response_model=List[ReviewListResponse])
def list_reviews(db: Session = Depends(get_db)):
    return db.query(Review).order_by(Review.created_at.desc()).all()

@router.get("/{review_id}", response_model=ReviewResponse)
def get_review_details(review_id: str, db: Session = Depends(get_db)):
    review = db.query(Review).filter(Review.id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    return review

@router.get("/{review_id}/clauses", response_model=List[ExtractedClauseResponse])
def get_review_clauses(review_id: str, db: Session = Depends(get_db)):
    clauses = db.query(ExtractedClause).filter(ExtractedClause.review_id == review_id).order_by(ExtractedClause.clause_index.asc()).all()
    return clauses

@router.post("/upload", response_model=ReviewResponse)
async def upload_and_review(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    init_default_policies_if_empty(db)
    filename = file.filename or "uploaded_agreement.pdf"
    file_bytes = await file.read()
    
    if len(file_bytes) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    review_id = str(uuid.uuid4())
    save_path = settings.UPLOAD_DIR / f"{review_id}_{filename}"
    with open(save_path, "wb") as f:
        f.write(file_bytes)

    # 1. Parse Document
    try:
        parsed_doc = DocumentParser.parse_document(filename, file_bytes)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse document: {str(e)}")

    # 2. Segment Clauses
    clauses_data = ClauseSplitter.split(parsed_doc)

    # 3. Retrieve Policies from DB
    rules_db = db.query(PolicyRule).filter(PolicyRule.is_active == True).all()
    rules = [
        {
            "id": r.id, "category": r.category, "name": r.name,
            "description": r.description, "min_months": r.min_months,
            "max_months": r.max_months, "min_days": r.min_days,
            "max_days": r.max_days, "max_return_days": r.max_return_days,
            "min_cure_days": r.min_cure_days,
            "severity_if_violated": r.severity_if_violated,
            "required": r.required, "prohibited_conditions": r.prohibited_conditions,
            "standard_position_text": r.standard_position_text, "is_active": r.is_active
        }
        for r in rules_db
    ]

    prohibited_db = db.query(ProhibitedTerm).filter(ProhibitedTerm.is_active == True).all()
    prohibited_terms = [
        {"id": p.id, "term": p.term, "description": p.description, "severity": p.severity, "is_active": p.is_active}
        for p in prohibited_db
    ]

    # 4. Run Analysis & Grounding
    findings_data, signer_summary, overall_status = LLMService.analyze_agreement(
        parsed_doc, clauses_data, rules, prohibited_terms
    )

    # Compute metrics
    match_count = sum(1 for f in findings_data if f.get("finding_type") == "MATCH")
    dev_count = sum(1 for f in findings_data if f.get("finding_type") == "DEVIATION")
    miss_count = sum(1 for f in findings_data if f.get("finding_type") == "MISSING")
    high_risk = sum(1 for f in findings_data if f.get("severity") in ["HIGH", "CRITICAL"])

    # 5. Persist to Database
    review = Review(
        id=review_id,
        filename=filename,
        file_type=parsed_doc.get("file_type", "pdf"),
        file_size_bytes=len(file_bytes),
        file_path=str(save_path),
        raw_text=parsed_doc.get("raw_text", ""),
        page_count=parsed_doc.get("page_count", 1),
        overall_status=overall_status,
        total_clauses=len(clauses_data),
        match_count=match_count,
        deviation_count=dev_count,
        missing_count=miss_count,
        high_risk_count=high_risk,
        signer_summary=signer_summary,
        human_status="PENDING_REVIEW",
        human_notes="",
        reviewed_by="",
        created_at=datetime.utcnow()
    )
    db.add(review)

    for c in clauses_data:
        clause_obj = ExtractedClause(
            id=c["id"],
            review_id=review_id,
            clause_index=c["clause_index"],
            title=c["title"],
            category=c["category"],
            raw_text=c["raw_text"],
            start_page=c["start_page"],
            end_page=c["end_page"],
            start_line=c["start_line"],
            end_line=c["end_line"]
        )
        db.add(clause_obj)

    for f in findings_data:
        finding_obj = Finding(
            id=f["id"],
            review_id=review_id,
            clause_id=f.get("clause_id"),
            finding_type=f["finding_type"],
            category=f.get("category", "General"),
            clause_name=f["clause_name"],
            severity=f["severity"],
            exact_quote=f.get("exact_quote", ""),
            page_number=f.get("page_number"),
            line_number=f.get("line_number"),
            company_standard=f["company_standard"],
            agreement_position=f["agreement_position"],
            plain_explanation=f["plain_explanation"],
            recommended_action=f["recommended_action"],
            is_evidence_verified=f.get("is_evidence_verified", True),
            evidence_match_score=f.get("evidence_match_score", 1.0),
            verification_note=f.get("verification_note", "Verified in document text")
        )
        db.add(finding_obj)

    db.commit()
    db.refresh(review)
    return review

@router.post("/load-sample", response_model=ReviewResponse)
def load_sample_review(sample_type: str = "demo", db: Session = Depends(get_db)):
    """Loads pre-built demo or clean agreement for immediate testing and demonstration."""
    from sample_data.sample_generator import generate_demo_lease_text, generate_clean_lease_text
    
    init_default_policies_if_empty(db)
    review_id = str(uuid.uuid4())
    
    if sample_type == "clean":
        filename = "Standard_Compliant_Lease_Agreement.pdf"
        raw_text = generate_clean_lease_text()
    else:
        filename = "Commercial_Lease_Agreement_PS05_Demo.docx"
        raw_text = generate_demo_lease_text()

    file_bytes = raw_text.encode("utf-8")
    save_path = settings.SAMPLE_DIR / f"{review_id}_{filename}"
    with open(save_path, "wb") as f:
        f.write(file_bytes)

    lines = [l.strip() for l in raw_text.splitlines() if l.strip()]
    parsed_doc = {
        "file_type": "docx" if "docx" in filename else "pdf",
        "page_count": 3,
        "pages": [
            {"page_number": 1, "text": "\n".join(lines[:15]), "lines": lines[:15]},
            {"page_number": 2, "text": "\n".join(lines[15:30]), "lines": lines[15:30]},
            {"page_number": 3, "text": "\n".join(lines[30:]), "lines": lines[30:]},
        ],
        "raw_text": raw_text,
        "total_lines": len(lines)
    }

    clauses_data = ClauseSplitter.split(parsed_doc)

    rules_db = db.query(PolicyRule).filter(PolicyRule.is_active == True).all()
    rules = [
        {
            "id": r.id, "category": r.category, "name": r.name,
            "description": r.description, "min_months": r.min_months,
            "max_months": r.max_months, "min_days": r.min_days,
            "max_days": r.max_days, "max_return_days": r.max_return_days,
            "min_cure_days": r.min_cure_days,
            "severity_if_violated": r.severity_if_violated,
            "required": r.required, "prohibited_conditions": r.prohibited_conditions,
            "standard_position_text": r.standard_position_text, "is_active": r.is_active
        }
        for r in rules_db
    ]

    prohibited_db = db.query(ProhibitedTerm).filter(ProhibitedTerm.is_active == True).all()
    prohibited_terms = [
        {"id": p.id, "term": p.term, "description": p.description, "severity": p.severity, "is_active": p.is_active}
        for p in prohibited_db
    ]

    findings_data, signer_summary, overall_status = LLMService.analyze_agreement(
        parsed_doc, clauses_data, rules, prohibited_terms
    )

    match_count = sum(1 for f in findings_data if f.get("finding_type") == "MATCH")
    dev_count = sum(1 for f in findings_data if f.get("finding_type") == "DEVIATION")
    miss_count = sum(1 for f in findings_data if f.get("finding_type") == "MISSING")
    high_risk = sum(1 for f in findings_data if f.get("severity") in ["HIGH", "CRITICAL"])

    review = Review(
        id=review_id,
        filename=filename,
        file_type=parsed_doc.get("file_type", "docx"),
        file_size_bytes=len(file_bytes),
        file_path=str(save_path),
        raw_text=raw_text,
        page_count=parsed_doc.get("page_count", 3),
        overall_status=overall_status,
        total_clauses=len(clauses_data),
        match_count=match_count,
        deviation_count=dev_count,
        missing_count=miss_count,
        high_risk_count=high_risk,
        signer_summary=signer_summary,
        human_status="PENDING_REVIEW",
        human_notes="",
        reviewed_by="",
        created_at=datetime.utcnow()
    )
    db.add(review)

    for c in clauses_data:
        clause_obj = ExtractedClause(
            id=c["id"],
            review_id=review_id,
            clause_index=c["clause_index"],
            title=c["title"],
            category=c["category"],
            raw_text=c["raw_text"],
            start_page=c["start_page"],
            end_page=c["end_page"],
            start_line=c["start_line"],
            end_line=c["end_line"]
        )
        db.add(clause_obj)

    for f in findings_data:
        finding_obj = Finding(
            id=f["id"],
            review_id=review_id,
            clause_id=f.get("clause_id"),
            finding_type=f["finding_type"],
            category=f.get("category", "General"),
            clause_name=f["clause_name"],
            severity=f["severity"],
            exact_quote=f.get("exact_quote", ""),
            page_number=f.get("page_number"),
            line_number=f.get("line_number"),
            company_standard=f["company_standard"],
            agreement_position=f["agreement_position"],
            plain_explanation=f["plain_explanation"],
            recommended_action=f["recommended_action"],
            is_evidence_verified=f.get("is_evidence_verified", True),
            evidence_match_score=f.get("evidence_match_score", 1.0),
            verification_note=f.get("verification_note", "Verified in document text")
        )
        db.add(finding_obj)

    db.commit()
    db.refresh(review)
    return review

@router.post("/{review_id}/adjudicate", response_model=ReviewResponse)
def adjudicate_review(review_id: str, payload: HumanReviewUpdateRequest, db: Session = Depends(get_db)):
    review = db.query(Review).filter(Review.id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")

    review.human_status = payload.human_status
    review.human_notes = payload.human_notes
    review.reviewed_by = payload.reviewed_by
    review.reviewed_at = datetime.utcnow()

    log_entry = HumanReviewLog(
        id=str(uuid.uuid4()),
        review_id=review_id,
        action="STATUS_UPDATE",
        performed_by=payload.reviewed_by,
        details={"new_status": payload.human_status, "notes": payload.human_notes}
    )
    db.add(log_entry)
    db.commit()
    db.refresh(review)
    return review

@router.post("/{review_id}/findings/{finding_id}/override", response_model=FindingResponse)
def override_finding(review_id: str, finding_id: str, payload: FindingOverrideRequest, db: Session = Depends(get_db)):
    finding = db.query(Finding).filter(Finding.id == finding_id, Finding.review_id == review_id).first()
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")

    finding.human_override = True
    finding.human_override_type = payload.override_type
    finding.human_override_comment = payload.comment

    log_entry = HumanReviewLog(
        id=str(uuid.uuid4()),
        review_id=review_id,
        action="FINDING_OVERRIDE",
        performed_by=payload.reviewer_name,
        details={"finding_id": finding_id, "override_type": payload.override_type, "comment": payload.comment}
    )
    db.add(log_entry)
    db.commit()
    db.refresh(finding)
    return finding
