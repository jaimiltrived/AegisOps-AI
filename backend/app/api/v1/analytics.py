from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.v1.projects import _get_authorized_project
from app.core.database import get_db
from app.models.user import User
from app.schemas.analytics import (
    CostAssumptions,
    CostEstimateResponse,
    ResourceIntelligenceResponse,
)
from app.services.analytics_engine import (
    compute_cost_estimate,
    compute_resource_intelligence,
)

router = APIRouter(prefix="/analytics", tags=["Resource & Cost Intelligence"])


@router.get("/resources", response_model=ResourceIntelligenceResponse)
def get_resource_intelligence(
    window_hours: int = Query(default=24, ge=1, le=720),
    project_id: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Analyze CPU, memory, and storage utilization trends from recorded MetricSnapshots."""
    if project_id:
        _get_authorized_project(project_id, current_user, db)
    return compute_resource_intelligence(db=db, window_hours=window_hours, project_id=project_id)


@router.get("/costs", response_model=CostEstimateResponse)
def get_cost_estimates(
    window_hours: int = Query(default=24, ge=1, le=720),
    project_id: Optional[str] = None,
    cpu_hourly_rate_usd: float = Query(default=0.04, ge=0.0),
    memory_gb_hourly_rate_usd: float = Query(default=0.01, ge=0.0),
    storage_gb_monthly_rate_usd: float = Query(default=0.10, ge=0.0),
    assumed_cpu_cores: float = Query(default=2.0, gt=0.0),
    assumed_memory_gb: float = Query(default=4.0, gt=0.0),
    assumed_storage_gb: float = Query(default=20.0, gt=0.0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Calculate configurable local infrastructure cost estimates (clearly labelled as estimates)."""
    if project_id:
        _get_authorized_project(project_id, current_user, db)

    try:
        assumptions = CostAssumptions(
            cpu_hourly_rate_usd=cpu_hourly_rate_usd,
            memory_gb_hourly_rate_usd=memory_gb_hourly_rate_usd,
            storage_gb_monthly_rate_usd=storage_gb_monthly_rate_usd,
            assumed_cpu_cores=assumed_cpu_cores,
            assumed_memory_gb=assumed_memory_gb,
            assumed_storage_gb=assumed_storage_gb,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    res_summary = compute_resource_intelligence(db=db, window_hours=window_hours, project_id=project_id)
    return compute_cost_estimate(res_summary, assumptions)
