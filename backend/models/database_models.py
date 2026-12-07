from datetime import datetime
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    full_name = Column(String, nullable=False)
    hashed_password = Column(String, nullable=False)
    company_id = Column(String, default="default_org", index=True, nullable=False)
    role = Column(String, default="LEGAL_REVIEWER") # "ADMIN", "LEGAL_REVIEWER", "VIEWER"
    created_at = Column(DateTime, default=datetime.utcnow)

class Review(Base):
    __tablename__ = "reviews"

    id = Column(String, primary_key=True, index=True) # UUID
    company_id = Column(String, default="default_org", index=True)
    filename = Column(String, nullable=False)
    file_type = Column(String, nullable=False) # "pdf", "docx"
    file_size_bytes = Column(Integer, nullable=False)
    file_path = Column(String, nullable=False)
    raw_text = Column(Text, nullable=False)
    page_count = Column(Integer, default=1)
    extraction_method = Column(String, default="native") # "native", "ocr", "hybrid"
    ocr_pages = Column(JSON, default=list)
    
    # Review status & metrics
    # Statuses: "CLEAN", "REVIEW REQUIRED", "HIGH PRIORITY REVIEW" (NEVER "APPROVED")
    overall_status = Column(String, default="REVIEW REQUIRED", index=True)
    total_clauses = Column(Integer, default=0)
    match_count = Column(Integer, default=0)
    deviation_count = Column(Integer, default=0)
    missing_count = Column(Integer, default=0)
    high_risk_count = Column(Integer, default=0)
    
    # Risk Assessment (0 - 100)
    risk_score = Column(Integer, default=0) # 0 to 100
    risk_category = Column(String, default="LOW") # "LOW", "MODERATE", "ELEVATED", "CRITICAL"
    category_scores = Column(JSON, default=dict) # e.g. {"Financial": 35, "Term & Termination": 20}
    risk_explanation = Column(JSON, default=list) # Per-finding explainable point breakdown
    
    # 3-4 point signer summary
    signer_summary = Column(JSON, default=list)
    
    # Human in the loop adjudication
    human_status = Column(String, default="PENDING_REVIEW") # "PENDING_REVIEW", "REVIEWED_ACCEPTED", "REVIEWED_REJECTED", "REVIEWED_FLAGGED_FOR_LEGAL"
    human_notes = Column(Text, default="")
    reviewed_by = Column(String, default="")
    reviewed_at = Column(DateTime, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    clauses = relationship("ExtractedClause", back_populates="review", cascade="all, delete-orphan")
    findings = relationship("Finding", back_populates="review", cascade="all, delete-orphan")
    audit_logs = relationship("HumanReviewLog", back_populates="review", cascade="all, delete-orphan")

class ExtractedClause(Base):
    __tablename__ = "extracted_clauses"

    id = Column(String, primary_key=True, index=True)
    review_id = Column(String, ForeignKey("reviews.id"), nullable=False)
    clause_index = Column(Integer, nullable=False)
    title = Column(String, nullable=False)
    category = Column(String, default="General")
    raw_text = Column(Text, nullable=False)
    start_page = Column(Integer, default=1)
    end_page = Column(Integer, default=1)
    start_line = Column(Integer, default=1)
    end_line = Column(Integer, default=1)

    review = relationship("Review", back_populates="clauses")
    findings = relationship("Finding", back_populates="clause")

class Finding(Base):
    __tablename__ = "findings"

    id = Column(String, primary_key=True, index=True)
    review_id = Column(String, ForeignKey("reviews.id"), nullable=False)
    clause_id = Column(String, ForeignKey("extracted_clauses.id"), nullable=True)
    
    finding_type = Column(String, nullable=False) # "MATCH", "DEVIATION", "MISSING"
    category = Column(String, default="General")
    clause_name = Column(String, nullable=False)
    severity = Column(String, nullable=False) # "LOW", "MEDIUM", "HIGH", "CRITICAL"
    
    exact_quote = Column(Text, default="") # Verbatim excerpt
    page_number = Column(Integer, nullable=True)
    line_number = Column(Integer, nullable=True)
    
    company_standard = Column(Text, nullable=False)
    agreement_position = Column(Text, nullable=False)
    plain_explanation = Column(Text, nullable=False)
    recommended_action = Column(Text, nullable=False)
    
    # Evidence Grounding Verification
    is_evidence_verified = Column(Boolean, default=True)
    evidence_match_score = Column(Float, default=1.0) # 0.0 to 1.0
    verification_note = Column(String, default="Verified in document text")

    # Intelligent Clause Matching & Confidence
    compliance_level = Column(String, default="FULL") # "FULL", "PARTIAL", "NON_COMPLIANT", "MISSING"
    confidence_score = Column(Float, default=1.0)
    is_ambiguous = Column(Boolean, default=False)
    ambiguous_phrases = Column(JSON, default=list)
    needs_human_review = Column(Boolean, default=False)
    
    # Human adjudication & override
    # Actions: "PENDING", "KEEP_AS_FLAGGED", "RESOLVE_DEVIATION", "OVERRIDE_SEVERITY", "DISMISS_FINDING"
    human_action = Column(String, default="PENDING")
    human_override = Column(Boolean, default=False)
    human_override_type = Column(String, nullable=True)
    human_override_comment = Column(Text, default="")
    resolved_by = Column(String, nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)

    review = relationship("Review", back_populates="findings")
    clause = relationship("ExtractedClause", back_populates="findings")

class PolicyRule(Base):
    __tablename__ = "policy_rules"

    id = Column(String, primary_key=True, index=True)
    company_id = Column(String, default="default_org", index=True)
    category = Column(String, nullable=False)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    min_months = Column(Float, nullable=True)
    max_months = Column(Float, nullable=True)
    min_days = Column(Integer, nullable=True)
    max_days = Column(Integer, nullable=True)
    max_return_days = Column(Integer, nullable=True)
    min_cure_days = Column(Integer, nullable=True)
    severity_if_violated = Column(String, default="HIGH")
    required = Column(Boolean, default=True)
    prohibited_conditions = Column(JSON, default=list)
    standard_position_text = Column(Text, nullable=False)
    is_active = Column(Boolean, default=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class ProhibitedTerm(Base):
    __tablename__ = "prohibited_terms"

    id = Column(String, primary_key=True, index=True)
    company_id = Column(String, default="default_org", index=True)
    term = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    severity = Column(String, default="CRITICAL")
    is_active = Column(Boolean, default=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class RiskWeightConfig(Base):
    __tablename__ = "risk_weight_configs"

    company_id = Column(String, primary_key=True, index=True)
    weights = Column(JSON, default=dict)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class HumanReviewLog(Base):
    __tablename__ = "human_review_logs"

    id = Column(String, primary_key=True, index=True)
    review_id = Column(String, ForeignKey("reviews.id"), nullable=False)
    finding_id = Column(String, nullable=True)
    action = Column(String, nullable=False) # "STATUS_UPDATE", "NOTE_ADDED", "FINDING_ADJUDICATION", "OVERRIDE"
    performed_by = Column(String, default="Legal Operations Specialist")
    reviewer_role = Column(String, default="LEGAL_REVIEWER")
    details = Column(JSON, default=dict) # Contains action_type, old_value, new_value, reason, etc.
    timestamp = Column(DateTime, default=datetime.utcnow)

    review = relationship("Review", back_populates="audit_logs")
