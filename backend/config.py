import os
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
    
    # Security & Auth Settings
    SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "ps05-legalops-local-dev-secret-change-in-prod")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480
    DEFAULT_COMPANY_ID: str = "default_org"
    MAX_UPLOAD_SIZE_BYTES: int = 25 * 1024 * 1024 # 25 MB limit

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
