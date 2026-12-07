import uuid
from datetime import datetime
from typing import List, Optional
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from database import get_db
from models.database_models import Review, ExtractedClause, Finding, PolicyRule, ProhibitedTerm, HumanReviewLog, User
from schemas.review_schemas import (
    ReviewResponse, ReviewListResponse, DashboardMetrics,
    HumanReviewUpdateRequest, FindingOverrideRequest, FindingAdjudicationRequest, FindingResponse,
    ExtractedClauseResponse, HumanReviewLogResponse, LeaseComparisonResponse, VersionDiffItem,
    ComparisonMatrixItem, LeaseQuestionRequest, LeaseQuestionResponse
)
from services.document_parser import DocumentParser, DocumentValidationError
from services.clause_splitter import ClauseSplitter
from services.policy_engine import PolicyEngine
from services.llm_service import LLMService
from services.comparison_service import LeaseComparisonService
from services.qa_service import LeaseQAService
from services.security import get_active_company_id, get_optional_user, require_reviewer_role
from api.policies import init_default_policies_if_empty, get_company_risk_weights
from config import settings

router = APIRouter(prefix="/reviews", tags=["Lease Reviews"])


def _get_company_review_or_404(review_id: str, company_id: str, db: Session) -> Review:
    review = db.query(Review).filter(Review.id == review_id, Review.company_id == company_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Review not found in active company workspace")
    return review


def _build_review_response(review: Review, db: Session) -> ReviewResponse:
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


def _persist_analysis_result(
    db: Session,
    company_id: str,
    review_id: str,
    filename: str,
    save_path: Path,
    file_size: int,
    parsed_doc: dict,
    clauses_data: list,
    findings_data: list,
    signer_summary: list,
    overall_status: str,
    actor_name: str,
    actor_role: str,
    extra_log_details: Optional[dict] = None
) -> ReviewResponse:
    weights = get_company_risk_weights(db, company_id)
    risk_score, risk_cat, cat_scores, risk_explanation = PolicyEngine.calculate_explainable_risk_score(
        findings_data, weights
    )

    match_count = sum(1 for f in findings_data if f.get("finding_type") == "MATCH")
    dev_count = sum(1 for f in findings_data if f.get("finding_type") == "DEVIATION")
    miss_count = sum(1 for f in findings_data if f.get("finding_type") == "MISSING")
    high_risk = sum(1 for f in findings_data if f.get("severity") in ["HIGH", "CRITICAL"])

    review = Review(
        id=review_id,
        company_id=company_id,
        filename=filename,
        file_type=parsed_doc.get("file_type", "pdf"),
        file_size_bytes=file_size,
        file_path=str(save_path),
        raw_text=parsed_doc.get("raw_text", ""),
        page_count=parsed_doc.get("page_count", 1),
        extraction_method=parsed_doc.get("extraction_method", "native"),
        ocr_pages=parsed_doc.get("ocr_pages", []),
        overall_status=overall_status,
        total_clauses=len(clauses_data),
        match_count=match_count,
        deviation_count=dev_count,
        missing_count=miss_count,
        high_risk_count=high_risk,
        risk_score=risk_score,
        risk_category=risk_cat,
        category_scores=cat_scores,
        risk_explanation=risk_explanation,
        signer_summary=signer_summary,
        human_status="PENDING_REVIEW",
        human_notes="",
        reviewed_by="",
        created_at=datetime.utcnow()
    )
    db.add(review)

    for c in clauses_data:
        db.add(ExtractedClause(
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
        ))

    for f in findings_data:
        db.add(Finding(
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
            verification_note=f.get("verification_note", "Verified in document text"),
            compliance_level=f.get("compliance_level", "FULL"),
            confidence_score=f.get("confidence_score", 1.0),
            is_ambiguous=f.get("is_ambiguous", False),
            ambiguous_phrases=f.get("ambiguous_phrases", []),
            needs_human_review=f.get("needs_human_review", False),
        ))

    details = {
        "status": overall_status,
        "risk_score": risk_score,
        "extraction_method": parsed_doc.get("extraction_method", "native"),
        "ocr_pages": parsed_doc.get("ocr_pages", []),
        "findings_count": len(findings_data),
        "company_id": company_id,
    }
    if extra_log_details:
        details.update(extra_log_details)

    db.add(HumanReviewLog(
        id=str(uuid.uuid4()),
        review_id=review_id,
        action="INITIAL_ANALYSIS",
        performed_by=actor_name,
        reviewer_role=actor_role,
        details=details
    ))

    db.commit()
    db.refresh(review)
    return _build_review_response(review, db)


def _load_active_policies(db: Session, company_id: str):
    rules_db = db.query(PolicyRule).filter(
        PolicyRule.company_id == company_id,
        PolicyRule.is_active == True
    ).all()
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
    prohibited_db = db.query(ProhibitedTerm).filter(
        ProhibitedTerm.company_id == company_id,
        ProhibitedTerm.is_active == True
    ).all()
    prohibited_terms = [
        {"id": p.id, "term": p.term, "description": p.description, "severity": p.severity, "is_active": p.is_active}
        for p in prohibited_db
    ]
    return rules, prohibited_terms


@router.get("/dashboard/metrics", response_model=DashboardMetrics)
def get_dashboard_metrics(
    company_id: str = Depends(get_active_company_id),
    db: Session = Depends(get_db)
):
    reviews = db.query(Review).filter(Review.company_id == company_id).order_by(Review.created_at.desc()).all()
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
def list_reviews(
    company_id: str = Depends(get_active_company_id),
    db: Session = Depends(get_db)
):
    return db.query(Review).filter(Review.company_id == company_id).order_by(Review.created_at.desc()).all()


@router.delete("/{review_id}")
def delete_review(
    review_id: str,
    company_id: str = Depends(get_active_company_id),
    _role=Depends(require_reviewer_role),
    db: Session = Depends(get_db)
):
    review = _get_company_review_or_404(review_id, company_id, db)
    try:
        file_path = Path(review.file_path)
        if file_path.exists() and file_path.is_file():
            file_path.unlink()
    except Exception:
        pass
    db.delete(review)
    db.commit()
    return {"message": "Review deleted successfully"}


@router.get("/{review_id}", response_model=ReviewResponse)
def get_review_details(
    review_id: str,
    company_id: str = Depends(get_active_company_id),
    db: Session = Depends(get_db)
):
    review = _get_company_review_or_404(review_id, company_id, db)
    return _build_review_response(review, db)


@router.get("/{review_id}/document")
def preview_uploaded_document(
    review_id: str,
    company_id: str = Depends(get_active_company_id),
    db: Session = Depends(get_db)
):
    """Serve the original uploaded PDF/DOCX safely for inline preview within company scope."""
    review = _get_company_review_or_404(review_id, company_id, db)
    file_path = Path(review.file_path).resolve()
    allowed_roots = [settings.UPLOAD_DIR.resolve(), settings.SAMPLE_DIR.resolve()]
    if not any(str(file_path).startswith(str(root)) for root in allowed_roots) or not file_path.exists():
        raise HTTPException(status_code=404, detail="Original document file is unavailable.")

    media_type = "application/pdf" if review.file_type == "pdf" else "application/octet-stream"
    safe_name = DocumentParser.sanitize_filename(review.filename)
    return FileResponse(
        path=str(file_path),
        media_type=media_type,
        headers={"Content-Disposition": f'inline; filename="{safe_name}"'}
    )


@router.get("/{review_id}/clauses", response_model=List[ExtractedClauseResponse])
def get_review_clauses(
    review_id: str,
    company_id: str = Depends(get_active_company_id),
    db: Session = Depends(get_db)
):
    _get_company_review_or_404(review_id, company_id, db)
    return (
        db.query(ExtractedClause)
        .filter(ExtractedClause.review_id == review_id)
        .order_by(ExtractedClause.clause_index.asc())
        .all()
    )


@router.get("/{review_id}/audit-trail", response_model=List[HumanReviewLogResponse])
def get_audit_trail(
    review_id: str,
    company_id: str = Depends(get_active_company_id),
    db: Session = Depends(get_db)
):
    _get_company_review_or_404(review_id, company_id, db)
    return (
        db.query(HumanReviewLog)
        .filter(HumanReviewLog.review_id == review_id)
        .order_by(HumanReviewLog.timestamp.desc())
        .all()
    )


@router.post("/upload", response_model=ReviewResponse)
async def upload_and_review(
    file: UploadFile = File(...),
    company_id: str = Depends(get_active_company_id),
    current_user: Optional[User] = Depends(get_optional_user),
    _role=Depends(require_reviewer_role),
    db: Session = Depends(get_db)
):
    init_default_policies_if_empty(db, company_id=company_id)
    file_bytes = await file.read()

    try:
        safe_filename = DocumentParser.validate_file(file.filename or "uploaded_agreement.pdf", file_bytes)
        parsed_doc = DocumentParser.parse_document(safe_filename, file_bytes)
    except DocumentValidationError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse document: {str(e)}")

    review_id = str(uuid.uuid4())
    company_dir = settings.UPLOAD_DIR / DocumentParser.sanitize_filename(company_id)
    company_dir.mkdir(parents=True, exist_ok=True)
    save_path = company_dir / f"{review_id}_{safe_filename}"
    with open(save_path, "wb") as f:
        f.write(file_bytes)

    clauses_data = ClauseSplitter.split(parsed_doc)
    rules, prohibited_terms = _load_active_policies(db, company_id)

    findings_data, signer_summary, overall_status = LLMService.analyze_agreement(
        parsed_doc, clauses_data, rules, prohibited_terms
    )

    actor_name = current_user.full_name if current_user else "AI Engine (Grounded PS05)"
    actor_role = current_user.role if current_user else "SYSTEM"

    return _persist_analysis_result(
        db=db,
        company_id=company_id,
        review_id=review_id,
        filename=safe_filename,
        save_path=save_path,
        file_size=len(file_bytes),
        parsed_doc=parsed_doc,
        clauses_data=clauses_data,
        findings_data=findings_data,
        signer_summary=signer_summary,
        overall_status=overall_status,
        actor_name=actor_name,
        actor_role=actor_role,
    )


@router.post("/load-sample", response_model=ReviewResponse)
def load_sample_review(
    sample_type: str = "demo",
    company_id: str = Depends(get_active_company_id),
    current_user: Optional[User] = Depends(get_optional_user),
    _role=Depends(require_reviewer_role),
    db: Session = Depends(get_db)
):
    from sample_data.sample_generator import generate_demo_lease_text, generate_clean_lease_text

    init_default_policies_if_empty(db, company_id=company_id)
    review_id = str(uuid.uuid4())

    if sample_type == "clean":
        filename = "Standard_Compliant_Lease_Agreement.pdf"
        raw_text = generate_clean_lease_text()
        canonical_sample = settings.SAMPLE_DIR / filename
    else:
        filename = "Commercial_Lease_Agreement_PS05_Demo.docx"
        raw_text = generate_demo_lease_text()
        canonical_sample = settings.SAMPLE_DIR / filename

    if canonical_sample.exists():
        file_bytes = canonical_sample.read_bytes()
        parsed_doc = DocumentParser.parse_document(filename, file_bytes)
    else:
        file_bytes = raw_text.encode("utf-8")
        lines = [l.strip() for l in raw_text.splitlines() if l.strip()]
        parsed_doc = {
            "file_type": "docx" if "docx" in filename else "pdf",
            "page_count": 1,
            "pages": [{"page_number": 1, "text": "\n".join(lines), "lines": lines, "ocr_used": False}],
            "raw_text": raw_text,
            "total_lines": len(lines),
            "extraction_method": "native",
            "ocr_pages": [],
        }

    company_dir = settings.UPLOAD_DIR / DocumentParser.sanitize_filename(company_id)
    company_dir.mkdir(parents=True, exist_ok=True)
    save_path = company_dir / f"{review_id}_{filename}"
    with open(save_path, "wb") as f:
        f.write(file_bytes)

    clauses_data = ClauseSplitter.split(parsed_doc)
    rules, prohibited_terms = _load_active_policies(db, company_id)

    findings_data, signer_summary, overall_status = LLMService.analyze_agreement(
        parsed_doc, clauses_data, rules, prohibited_terms
    )

    actor_name = current_user.full_name if current_user else "AI Engine (Grounded PS05)"
    actor_role = current_user.role if current_user else "SYSTEM"

    return _persist_analysis_result(
        db=db,
        company_id=company_id,
        review_id=review_id,
        filename=filename,
        save_path=save_path,
        file_size=len(file_bytes),
        parsed_doc=parsed_doc,
        clauses_data=clauses_data,
        findings_data=findings_data,
        signer_summary=signer_summary,
        overall_status=overall_status,
        actor_name=actor_name,
        actor_role=actor_role,
        extra_log_details={"sample_type": sample_type},
    )


@router.post("/{review_id}/adjudicate", response_model=ReviewResponse)
def adjudicate_review(
    review_id: str,
    payload: HumanReviewUpdateRequest,
    company_id: str = Depends(get_active_company_id),
    current_user: Optional[User] = Depends(get_optional_user),
    _role=Depends(require_reviewer_role),
    db: Session = Depends(get_db)
):
    review = _get_company_review_or_404(review_id, company_id, db)

    old_status = review.human_status
    old_notes = review.human_notes
    reviewer_identity = current_user.full_name if current_user else payload.reviewed_by
    reviewer_role = current_user.role if current_user else "LEGAL_REVIEWER"

    review.human_status = payload.human_status
    review.human_notes = payload.human_notes
    review.reviewed_by = reviewer_identity
    review.reviewed_at = datetime.utcnow()

    log_entry = HumanReviewLog(
        id=str(uuid.uuid4()),
        review_id=review_id,
        action="OVERALL_STATUS_UPDATE",
        performed_by=reviewer_identity,
        reviewer_role=reviewer_role,
        details={
            "old_status": old_status,
            "new_status": payload.human_status,
            "previous_notes": old_notes,
            "notes": payload.human_notes
        }
    )
    db.add(log_entry)
    db.commit()
    db.refresh(review)
    return _build_review_response(review, db)


@router.post("/{review_id}/findings/{finding_id}/override", response_model=FindingResponse)
def override_finding(
    review_id: str,
    finding_id: str,
    payload: FindingOverrideRequest,
    company_id: str = Depends(get_active_company_id),
    current_user: Optional[User] = Depends(get_optional_user),
    _role=Depends(require_reviewer_role),
    db: Session = Depends(get_db)
):
    _get_company_review_or_404(review_id, company_id, db)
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
    old_severity = finding.severity
    reviewer_identity = current_user.full_name if current_user else payload.reviewer_name
    reviewer_role = current_user.role if current_user else "LEGAL_REVIEWER"

    finding.human_action = mapped_action
    finding.human_override = True
    finding.human_override_type = payload.override_type
    finding.human_override_comment = payload.comment
    finding.resolved_by = reviewer_identity
    finding.resolved_at = datetime.utcnow()

    db.add(HumanReviewLog(
        id=str(uuid.uuid4()),
        review_id=review_id,
        finding_id=finding_id,
        action="FINDING_ADJUDICATION",
        performed_by=reviewer_identity,
        reviewer_role=reviewer_role,
        details={
            "clause_name": finding.clause_name,
            "old_action": old_action,
            "new_action": mapped_action,
            "old_severity": old_severity,
            "severity": finding.severity,
            "rationale": payload.comment,
        }
    ))
    db.commit()
    db.refresh(finding)
    return finding


@router.post("/{review_id}/findings/{finding_id}/adjudicate", response_model=FindingResponse)
def adjudicate_finding(
    review_id: str,
    finding_id: str,
    payload: FindingAdjudicationRequest,
    company_id: str = Depends(get_active_company_id),
    current_user: Optional[User] = Depends(get_optional_user),
    _role=Depends(require_reviewer_role),
    db: Session = Depends(get_db)
):
    _get_company_review_or_404(review_id, company_id, db)
    finding = db.query(Finding).filter(Finding.id == finding_id, Finding.review_id == review_id).first()
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")

    old_action = finding.human_action
    old_severity = finding.severity
    reviewer_identity = current_user.full_name if current_user else payload.reviewer_name
    reviewer_role = current_user.role if current_user else "LEGAL_REVIEWER"

    finding.human_action = payload.action
    finding.human_override = True
    finding.human_override_type = payload.action
    finding.human_override_comment = payload.rationale
    finding.resolved_by = reviewer_identity
    finding.resolved_at = datetime.utcnow()

    if payload.override_severity:
        finding.severity = payload.override_severity

    db.add(HumanReviewLog(
        id=str(uuid.uuid4()),
        review_id=review_id,
        finding_id=finding_id,
        action="FINDING_ADJUDICATION",
        performed_by=reviewer_identity,
        reviewer_role=reviewer_role,
        details={
            "clause_name": finding.clause_name,
            "old_action": old_action,
            "new_action": payload.action,
            "old_severity": old_severity,
            "severity": finding.severity,
            "rationale": payload.rationale,
        }
    ))
    db.commit()
    db.refresh(finding)
    return finding


@router.post("/{review_id}/ask", response_model=LeaseQuestionResponse)
def ask_lease_question(
    review_id: str,
    payload: LeaseQuestionRequest,
    company_id: str = Depends(get_active_company_id),
    db: Session = Depends(get_db)
):
    """Grounded AI Question Answering returning verified verbatim quotes and page numbers."""
    review = _get_company_review_or_404(review_id, company_id, db)
    clauses_db = (
        db.query(ExtractedClause)
        .filter(ExtractedClause.review_id == review_id)
        .order_by(ExtractedClause.clause_index.asc())
        .all()
    )
    clauses = [
        {
            "id": c.id,
            "title": c.title,
            "category": c.category,
            "raw_text": c.raw_text,
            "start_page": c.start_page,
            "end_page": c.end_page,
        }
        for c in clauses_db
    ]
    # Reconstruct page buckets from clauses/raw_text for verification
    pages_map: dict[int, list[str]] = {}
    for c in clauses:
        pages_map.setdefault(c["start_page"], []).append(c["raw_text"])
    pages = [{"page_number": p, "text": "\n".join(txts)} for p, txts in sorted(pages_map.items())]

    result = LeaseQAService.answer_question(payload.question, clauses, review.raw_text, pages)
    return LeaseQuestionResponse(**result)


@router.post("/compare", response_model=LeaseComparisonResponse)
def compare_lease_versions(
    v1_id: str = Query(...),
    v2_id: str = Query(...),
    company_id: str = Depends(get_active_company_id),
    db: Session = Depends(get_db)
):
    v1 = db.query(Review).filter(Review.id == v1_id, Review.company_id == company_id).first()
    v2 = db.query(Review).filter(Review.id == v2_id, Review.company_id == company_id).first()
    if not v1 or not v2:
        raise HTTPException(status_code=404, detail="One or both review versions were not found in your workspace.")

    v1_findings_map = {LeaseComparisonService.canonical_policy_key(f.clause_name): f for f in v1.findings}
    v2_findings_map = {LeaseComparisonService.canonical_policy_key(f.clause_name): f for f in v2.findings}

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

    v1_clauses = db.query(ExtractedClause).filter(ExtractedClause.review_id == v1.id).order_by(ExtractedClause.clause_index.asc()).all()
    v2_clauses = db.query(ExtractedClause).filter(ExtractedClause.review_id == v2.id).order_by(ExtractedClause.clause_index.asc()).all()
    clause_diffs, added_cnt, removed_cnt, modified_cnt = LeaseComparisonService.compare_clauses(v1_clauses, v2_clauses)

    score_delta = v2.risk_score - v1.risk_score
    if score_delta < 0:
        exec_summary = (
            f"Risk reduced by {abs(score_delta)} points from V1 ({v1.risk_score}/100) to V2 ({v2.risk_score}/100). "
            f"{resolved_count} deviation(s) resolved; clauses: +{added_cnt} added, -{removed_cnt} removed, {modified_cnt} modified."
        )
    elif score_delta > 0:
        exec_summary = (
            f"Risk increased by {score_delta} points from V1 ({v1.risk_score}/100) to V2 ({v2.risk_score}/100). "
            f"Clauses: +{added_cnt} added, -{removed_cnt} removed, {modified_cnt} modified."
        )
    else:
        exec_summary = (
            f"Risk profile unchanged at {v1.risk_score}/100. "
            f"Clauses: +{added_cnt} added, -{removed_cnt} removed, {modified_cnt} modified."
        )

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
        added_clauses_count=added_cnt,
        removed_clauses_count=removed_cnt,
        modified_clauses_count=modified_cnt,
        differences=differences,
        clause_diffs=clause_diffs,
        executive_summary=exec_summary
    )
