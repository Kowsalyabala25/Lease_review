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
            ("risk_score", "INTEGER DEFAULT 0"),
            ("risk_category", "VARCHAR DEFAULT 'LOW'"),
            ("category_scores", "JSON DEFAULT '{}'"),
        ],
        "findings": [
            ("human_action", "VARCHAR DEFAULT 'PENDING'"),
            ("resolved_by", "VARCHAR"),
            ("resolved_at", "DATETIME"),
        ],
        "human_review_logs": [
            ("finding_id", "VARCHAR"),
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
