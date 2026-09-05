import os
from pathlib import Path

BASE_DIR = Path(r"C:\Users\Asus\.gemini\antigravity\scratch\lease-review-assistant\backend")

# config.py
config_py = '''import os
from pathlib import Path
from pydantic_settings import BaseSettings

BASE_DIR = Path(__file__).resolve().parent

class Settings(BaseSettings):
    APP_NAME: str = "Legal Operations - Lease Review Assistant"
    TRACK_ID: str = "PS05"
    ENV: str = "development"
    DEBUG: bool = True
    DATABASE_URL: str = f"sqlite:///{BASE_DIR}/lease_review.db"
    UPLOAD_DIR: Path = BASE_DIR / "uploads"
    SAMPLE_DIR: Path = BASE_DIR / "sample_data"
    POLICIES_FILE: Path = BASE_DIR / "policies" / "company_standards.json"
    
    # LLM Settings
    GEMINI_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    DEFAULT_LLM_PROVIDER: str = "gemini" # "gemini", "openai", "fallback"
    GEMINI_MODEL: str = "gemini-2.5-flash"
    OPENAI_MODEL: str = "gpt-4o-mini"
    
    # CORS
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "*"
    ]

    class Config:
        env_file = BASE_DIR / ".env"
        extra = "ignore"

settings = Settings()
settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
settings.SAMPLE_DIR.mkdir(parents=True, exist_ok=True)
'''

# database.py
database_py = '''from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from config import settings

engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
'''

# models/__init__.py
models_init = '''from database import Base
from models.database_models import Review, ExtractedClause, PolicyRule, ProhibitedTerm, Finding, HumanReviewLog
'''

# models/database_models.py
models_db = '''from datetime import datetime
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from database import Base

class Review(Base):
    __tablename__ = "reviews"

    id = Column(String, primary_key=True, index=True) # UUID
    filename = Column(String, nullable=False)
    file_type = Column(String, nullable=False) # "pdf", "docx"
    file_size_bytes = Column(Integer, nullable=False)
    file_path = Column(String, nullable=False)
    raw_text = Column(Text, nullable=False)
    page_count = Column(Integer, default=1)
    
    # Review status & metrics
    # Statuses: "CLEAN", "REVIEW REQUIRED", "HIGH PRIORITY REVIEW" (NEVER "APPROVED")
    overall_status = Column(String, default="REVIEW REQUIRED", index=True)
    total_clauses = Column(Integer, default=0)
    match_count = Column(Integer, default=0)
    deviation_count = Column(Integer, default=0)
    missing_count = Column(Integer, default=0)
    high_risk_count = Column(Integer, default=0)
    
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
    
    # Human override
    human_override = Column(Boolean, default=False)
    human_override_type = Column(String, nullable=True) # "DISMISSED", "CONFIRMED", "MODIFIED"
    human_override_comment = Column(Text, default="")
    
    created_at = Column(DateTime, default=datetime.utcnow)

    review = relationship("Review", back_populates="findings")
    clause = relationship("ExtractedClause", back_populates="findings")

class PolicyRule(Base):
    __tablename__ = "policy_rules"

    id = Column(String, primary_key=True, index=True)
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
    term = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    severity = Column(String, default="CRITICAL")
    is_active = Column(Boolean, default=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class HumanReviewLog(Base):
    __tablename__ = "human_review_logs"

    id = Column(String, primary_key=True, index=True)
    review_id = Column(String, ForeignKey("reviews.id"), nullable=False)
    action = Column(String, nullable=False) # "STATUS_UPDATE", "NOTE_ADDED", "FINDING_OVERRIDE"
    performed_by = Column(String, default="Legal Operations Specialist")
    details = Column(JSON, default=dict)
    timestamp = Column(DateTime, default=datetime.utcnow)

    review = relationship("Review", back_populates="audit_logs")
'''

(BASE_DIR / "config.py").write_text(config_py, encoding="utf-8")
(BASE_DIR / "database.py").write_text(database_py, encoding="utf-8")
(BASE_DIR / "models" / "__init__.py").write_text(models_init, encoding="utf-8")
(BASE_DIR / "models" / "database_models.py").write_text(models_db, encoding="utf-8")

print("Created config, database, and models")
