import uuid
from datetime import datetime
from typing import List, Optional
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from sqlalchemy.orm import Session
from database import get_db
from models.database_models import Review, ExtractedClause, Finding, PolicyRule, ProhibitedTerm, HumanReviewLog
from schemas.review_schemas import (
    ReviewResponse, ReviewListResponse, DashboardMetrics,
    HumanReviewUpdateRequest, FindingOverrideRequest, FindingAdjudicationRequest, FindingResponse,
    ExtractedClauseResponse, HumanReviewLogResponse, LeaseComparisonResponse, VersionDiffItem,
    ComparisonMatrixItem
)
from services.document_parser import DocumentParser
from services.clause_splitter import ClauseSplitter
from services.policy_engine import PolicyEngine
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
    avg_score = round(sum(r.risk_score for r in reviews) / max(1, total_reviews)) if total_reviews > 0 else 0
    
    return {
        "total_reviews": total_reviews,
        "clean_reviews": clean_reviews,
        "review_required": review_req,
        "high_priority_reviews": high_prio,
        "total_deviations": tot_deviations,
        "total_missing_protections": tot_missing,
        "total_high_risk_findings": tot_high_risk,
        "avg_risk_score": avg_score,
        "recent_reviews": reviews[:10]
    }

@router.get("", response_model=List[ReviewListResponse])
def list_reviews(db: Session = Depends(get_db)):
    return db.query(Review).order_by(Review.created_at.desc()).all()

@router.delete("/{review_id}")
def delete_review(review_id: str, db: Session = Depends(get_db)):
    review = db.query(Review).filter(Review.id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    try:
        file_path = Path(review.file_path)
        if file_path.exists() and file_path.is_file():
            file_path.unlink()
    except Exception:
        pass
    db.delete(review)
    db.commit()
    return {"message": "Review deleted successfully"}

def _build_review_response(review: Review, db: Session) -> ReviewResponse:
    rules_db = db.query(PolicyRule).all()
    rules = [{"id": r.id, "name": r.name, "category": r.category, "description": r.description, "standard_position_text": r.standard_position_text, "is_active": r.is_active} for r in rules_db]
    prohibited_db = db.query(ProhibitedTerm).all()
    prohibited_terms = [{"id": p.id, "term": p.term, "description": p.description, "severity": p.severity, "is_active": p.is_active} for p in prohibited_db]
    
    findings_dicts = [
        {
            "id": f.id, "clause_name": f.clause_name, "category": f.category,
            "finding_type": f.finding_type, "severity": f.severity,
            "company_standard": f.company_standard, "agreement_position": f.agreement_position,
            "plain_explanation": f.plain_explanation, "exact_quote": f.exact_quote,
            "page_number": f.page_number
        }
        for f in review.findings
    ]
    matrix = PolicyEngine.generate_comparison_matrix(findings_dicts, rules, prohibited_terms)
    res = ReviewResponse.model_validate(review)
    res.comparison_matrix = [ComparisonMatrixItem(**item) for item in matrix]
    return res

@router.get("/{review_id}", response_model=ReviewResponse)
def get_review_details(review_id: str, db: Session = Depends(get_db)):
    review = db.query(Review).filter(Review.id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    return _build_review_response(review, db)

@router.get("/{review_id}/clauses", response_model=List[ExtractedClauseResponse])
def get_review_clauses(review_id: str, db: Session = Depends(get_db)):
    return db.query(ExtractedClause).filter(ExtractedClause.review_id == review_id).order_by(ExtractedClause.clause_index.asc()).all()

@router.get("/{review_id}/audit-trail", response_model=List[HumanReviewLogResponse])
def get_audit_trail(review_id: str, db: Session = Depends(get_db)):
    return db.query(HumanReviewLog).filter(HumanReviewLog.review_id == review_id).order_by(HumanReviewLog.timestamp.desc()).all()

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

    # Compute risk score and category breakdown
    risk_score, risk_cat, cat_scores = PolicyEngine.calculate_risk_score(findings_data)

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
        risk_score=risk_score,
        risk_category=risk_cat,
        category_scores=cat_scores,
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

    # Initial Audit Log
    log_entry = HumanReviewLog(
        id=str(uuid.uuid4()),
        review_id=review_id,
        action="INITIAL_ANALYSIS",
        performed_by="AI Engine (Grounded PS05)",
        details={"status": overall_status, "risk_score": risk_score, "findings_count": len(findings_data)}
    )
    db.add(log_entry)

    db.commit()
    db.refresh(review)

    matrix = PolicyEngine.generate_comparison_matrix(findings_data, rules, prohibited_terms)
    res = ReviewResponse.model_validate(review)
    res.comparison_matrix = [ComparisonMatrixItem(**item) for item in matrix]
    return res

@router.post("/load-sample", response_model=ReviewResponse)
def load_sample_review(sample_type: str = "demo", db: Session = Depends(get_db)):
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
    save_path = settings.UPLOAD_DIR / f"{review_id}_{filename}"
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

    risk_score, risk_cat, cat_scores = PolicyEngine.calculate_risk_score(findings_data)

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
        risk_score=risk_score,
        risk_category=risk_cat,
        category_scores=cat_scores,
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

    log_entry = HumanReviewLog(
        id=str(uuid.uuid4()),
        review_id=review_id,
        action="INITIAL_ANALYSIS",
        performed_by="AI Engine (Grounded PS05)",
        details={"status": overall_status, "risk_score": risk_score, "sample_type": sample_type}
    )
    db.add(log_entry)

    db.commit()
    db.refresh(review)

    matrix = PolicyEngine.generate_comparison_matrix(findings_data, rules, prohibited_terms)
    res = ReviewResponse.model_validate(review)
    res.comparison_matrix = [ComparisonMatrixItem(**item) for item in matrix]
    return res

@router.post("/{review_id}/adjudicate", response_model=ReviewResponse)
def adjudicate_review(review_id: str, payload: HumanReviewUpdateRequest, db: Session = Depends(get_db)):
    review = db.query(Review).filter(Review.id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")

    old_status = review.human_status
    review.human_status = payload.human_status
    review.human_notes = payload.human_notes
    review.reviewed_by = payload.reviewed_by
    review.reviewed_at = datetime.utcnow()

    log_entry = HumanReviewLog(
        id=str(uuid.uuid4()),
        review_id=review_id,
        action="OVERALL_STATUS_UPDATE",
        performed_by=payload.reviewed_by,
        details={"old_status": old_status, "new_status": payload.human_status, "notes": payload.human_notes}
    )
    db.add(log_entry)
    db.commit()
    db.refresh(review)
    return _build_review_response(review, db)

@router.post("/{review_id}/findings/{finding_id}/override", response_model=FindingResponse)
def override_finding(review_id: str, finding_id: str, payload: FindingOverrideRequest, db: Session = Depends(get_db)):
    finding = db.query(Finding).filter(Finding.id == finding_id, Finding.review_id == review_id).first()
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")

    action_map = {
        "DISMISSED": "DISMISS_FINDING",
        "CONFIRMED": "KEEP_AS_FLAGGED",
        "MODIFIED": "RESOLVE_DEVIATION"
    }
    mapped_action = action_map.get(payload.override_type, payload.override_type)
    old_action = finding.human_action
    finding.human_action = mapped_action
    finding.human_override = True
    finding.human_override_type = payload.override_type
    finding.human_override_comment = payload.comment
    finding.resolved_by = payload.reviewer_name
    finding.resolved_at = datetime.utcnow()

    log_entry = HumanReviewLog(
        id=str(uuid.uuid4()),
        review_id=review_id,
        finding_id=finding_id,
        action="FINDING_ADJUDICATION",
        performed_by=payload.reviewer_name,
        details={
            "clause_name": finding.clause_name,
            "old_action": old_action,
            "new_action": mapped_action,
            "rationale": payload.comment,
            "severity": finding.severity
        }
    )
    db.add(log_entry)
    db.commit()
    db.refresh(finding)
    return finding

@router.post("/{review_id}/findings/{finding_id}/adjudicate", response_model=FindingResponse)
def adjudicate_finding(review_id: str, finding_id: str, payload: FindingAdjudicationRequest, db: Session = Depends(get_db)):
    finding = db.query(Finding).filter(Finding.id == finding_id, Finding.review_id == review_id).first()
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")

    old_action = finding.human_action
    finding.human_action = payload.action
    finding.human_override = True
    finding.human_override_type = payload.action
    finding.human_override_comment = payload.rationale
    finding.resolved_by = payload.reviewer_name
    finding.resolved_at = datetime.utcnow()

    if payload.override_severity:
        finding.severity = payload.override_severity

    log_entry = HumanReviewLog(
        id=str(uuid.uuid4()),
        review_id=review_id,
        finding_id=finding_id,
        action="FINDING_ADJUDICATION",
        performed_by=payload.reviewer_name,
        details={
            "clause_name": finding.clause_name,
            "old_action": old_action,
            "new_action": payload.action,
            "rationale": payload.rationale,
            "severity": finding.severity
        }
    )
    db.add(log_entry)
    db.commit()
    db.refresh(finding)
    return finding

def _canonical_policy_key(clause_name: str) -> str:
    low = clause_name.lower()
    if "security deposit" in low:
        return "Security Deposit"
    if "deposit return" in low:
        return "Deposit Return Timeline"
    if "notice" in low:
        return "Notice Period"
    if "maintenance" in low:
        return "Maintenance Responsibility"
    if "property damage" in low or "indemnification" in low:
        return "Property Damage Responsibility"
    return clause_name

@router.post("/compare", response_model=LeaseComparisonResponse)
def compare_lease_versions(v1_id: str = Query(...), v2_id: str = Query(...), db: Session = Depends(get_db)):
    v1 = db.query(Review).filter(Review.id == v1_id).first()
    v2 = db.query(Review).filter(Review.id == v2_id).first()
    if not v1 or not v2:
        raise HTTPException(status_code=404, detail="One or both review versions were not found.")

    v1_findings_map = {_canonical_policy_key(f.clause_name): f for f in v1.findings}
    v2_findings_map = {_canonical_policy_key(f.clause_name): f for f in v2.findings}

    all_clause_names = sorted(list(set(list(v1_findings_map.keys()) + list(v2_findings_map.keys()))))
    differences: List[VersionDiffItem] = []
    resolved_count = 0
    remaining_count = 0

    for name in all_clause_names:
        f1 = v1_findings_map.get(name)
        f2 = v2_findings_map.get(name)

        f1_type = f1.finding_type if f1 else "NOT_PRESENT"
        f2_type = f2.finding_type if f2 else "NOT_PRESENT"
        f1_pos = f1.agreement_position if f1 else "Not present / removed"
        f2_pos = f2.agreement_position if f2 else "Removed / compliant in V2"
        cat = f1.category if f1 else (f2.category if f2 else "General")

        if f1_type in ["DEVIATION", "MISSING"] and (f2_type == "MATCH" or (f2_type == "NOT_PRESENT" and "Prohibited" in name)):
            change = "RESOLVED"
            resolved_count += 1
            comm = f"Successfully remediated in V2 ({f2_pos})."
        elif f1_type in ["MATCH", "NOT_PRESENT"] and f2_type in ["DEVIATION", "MISSING"]:
            change = "WORSENED"
            remaining_count += 1
            comm = f"New deviation introduced in V2: {f2_pos}."
        elif f2_type in ["DEVIATION", "MISSING"]:
            change = "UNCHANGED"
            remaining_count += 1
            comm = f"Deviation remains unresolved in V2: {f2_pos}."
        else:
            change = "NEW_MATCH"
            comm = "Compliant across both versions."

        differences.append(VersionDiffItem(
            policy_name=name,
            category=cat,
            v1_status=f1_type,
            v2_status=f2_type,
            v1_position=f1_pos,
            v2_position=f2_pos,
            status_change=change,
            delta_commentary=comm
        ))

    score_delta = v2.risk_score - v1.risk_score
    if score_delta < 0:
        exec_summary = f"Risk reduced significantly by {abs(score_delta)} points from V1 (Risk: {v1.risk_score}) to V2 (Risk: {v2.risk_score}). {resolved_count} deviation(s) were successfully resolved."
    elif score_delta > 0:
        exec_summary = f"Risk increased by {score_delta} points from V1 (Risk: {v1.risk_score}) to V2 (Risk: {v2.risk_score}). Please review newly introduced deviations."
    else:
        exec_summary = f"Risk profile remained identical at {v1.risk_score} points between V1 and V2."

    return LeaseComparisonResponse(
        v1_review=ReviewListResponse.model_validate(v1),
        v2_review=ReviewListResponse.model_validate(v2),
        v1_risk_score=v1.risk_score,
        v2_risk_score=v2.risk_score,
        risk_score_delta=score_delta,
        v1_status=v1.overall_status,
        v2_status=v2.overall_status,
        resolved_deviations_count=resolved_count,
        remaining_deviations_count=remaining_count,
        differences=differences,
        executive_summary=exec_summary
    )
