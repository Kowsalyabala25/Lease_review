from fastapi import APIRouter
from api.health import router as health_router
from api.auth import router as auth_router
from api.policies import router as policies_router
from api.reviews import router as reviews_router
from api.reports import router as reports_router
from api.evaluation import router as evaluation_router

api_router = APIRouter(prefix="/api")
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(policies_router)
api_router.include_router(reviews_router)
api_router.include_router(reports_router)
api_router.include_router(evaluation_router)
