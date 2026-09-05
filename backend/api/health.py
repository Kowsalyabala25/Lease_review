from fastapi import APIRouter
from config import settings

router = APIRouter(prefix="/health", tags=["Health"])

@router.get("")
def health_check():
    return {
        "status": "healthy",
        "app_name": settings.APP_NAME,
        "track_id": settings.TRACK_ID,
        "llm_gemini_configured": bool(settings.GEMINI_API_KEY),
        "llm_openai_configured": bool(settings.OPENAI_API_KEY),
        "disclaimer": "AI REVIEW — HUMAN DECISION REQUIRED. Flags deviations but never approves agreements."
    }
