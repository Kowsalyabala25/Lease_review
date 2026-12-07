import uvicorn
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import engine, Base, SessionLocal, ensure_sqlite_schema
from config import settings
from api import api_router
from api.policies import init_default_policies_if_empty

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database tables and apply non-destructive column migrations
    Base.metadata.create_all(bind=engine)
    ensure_sqlite_schema()
    db = SessionLocal()
    try:
        init_default_policies_if_empty(db)
    finally:
        db.close()
    yield

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Legal Operations – Lease Agreement Review Assistant (PS05) with Evidence Grounding and Human Adjudication",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)

@app.get("/")
def root():
    return {
        "message": f"Welcome to {settings.APP_NAME} (TRACK_ID: {settings.TRACK_ID})",
        "docs_url": "/docs",
        "status": "online",
        "disclaimer": "AI REVIEW — HUMAN DECISION REQUIRED"
    }

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
