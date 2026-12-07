from fastapi import APIRouter
from evaluation.evaluate import run_evaluation

router = APIRouter(prefix="/evaluation", tags=["Research Evaluation"])


@router.get("/metrics")
def get_research_evaluation_metrics():
    """Run live benchmark evaluation on the ground-truth dataset and return real metrics."""
    return run_evaluation()
