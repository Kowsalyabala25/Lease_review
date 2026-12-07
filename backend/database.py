from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker
from config import settings

engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def ensure_sqlite_schema():
    """Safely add newly introduced columns to existing SQLite tables if missing."""
    if "sqlite" not in settings.DATABASE_URL:
        return
    migrations = {
        "reviews": [
            ("company_id", "VARCHAR DEFAULT 'default_org'"),
            ("extraction_method", "VARCHAR DEFAULT 'native'"),
            ("ocr_pages", "JSON DEFAULT '[]'"),
            ("risk_score", "INTEGER DEFAULT 0"),
            ("risk_category", "VARCHAR DEFAULT 'LOW'"),
            ("category_scores", "JSON DEFAULT '{}'"),
            ("risk_explanation", "JSON DEFAULT '[]'"),
        ],
        "findings": [
            ("compliance_level", "VARCHAR DEFAULT 'FULL'"),
            ("confidence_score", "FLOAT DEFAULT 1.0"),
            ("is_ambiguous", "BOOLEAN DEFAULT 0"),
            ("ambiguous_phrases", "JSON DEFAULT '[]'"),
            ("needs_human_review", "BOOLEAN DEFAULT 0"),
            ("human_action", "VARCHAR DEFAULT 'PENDING'"),
            ("resolved_by", "VARCHAR"),
            ("resolved_at", "DATETIME"),
        ],
        "policy_rules": [
            ("company_id", "VARCHAR DEFAULT 'default_org'"),
        ],
        "prohibited_terms": [
            ("company_id", "VARCHAR DEFAULT 'default_org'"),
        ],
        "human_review_logs": [
            ("finding_id", "VARCHAR"),
            ("reviewer_role", "VARCHAR DEFAULT 'LEGAL_REVIEWER'"),
        ],
    }
    with engine.begin() as conn:
        for table, cols in migrations.items():
            existing = {
                row[1] for row in conn.execute(text(f"PRAGMA table_info({table})")).fetchall()
            }
            if not existing:
                continue
            for col_name, col_def in cols:
                if col_name not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_def}"))

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
