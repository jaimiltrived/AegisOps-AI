from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User, UserRole
from app.schemas.analytics import ReliabilityReportResponse, ReportsOverviewResponse
from app.services.analytics_engine import compute_reliability_report, compute_reports_overview

router = APIRouter(prefix="/reports", tags=["Reliability & Analytics Reports"])


def _resolve_window(
    start_date: Optional[datetime],
    end_date: Optional[datetime],
) -> tuple[datetime, datetime]:
    end_dt = end_date or datetime.now(timezone.utc)
    start_dt = start_date or (end_dt - timedelta(days=30))
    if start_dt.tzinfo is None:
        start_dt = start_dt.replace(tzinfo=timezone.utc)
    if end_dt.tzinfo is None:
        end_dt = end_dt.replace(tzinfo=timezone.utc)
    if start_dt >= end_dt:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="start_date must be strictly before end_date",
        )
    return start_dt, end_dt


@router.get("/overview", response_model=ReportsOverviewResponse)
def get_reports_overview(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return high-level platform counts and reliability metrics for authorized projects."""
    start_dt, end_dt = _resolve_window(start_date, end_date)
    owner_id = None if current_user.role == UserRole.ADMINISTRATOR else current_user.id
    return compute_reports_overview(db=db, window_start=start_dt, window_end=end_dt, owner_id=owner_id)


@router.get("/reliability", response_model=ReliabilityReportResponse)
def get_reliability_report(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Calculate MTTD, MTTR, Deployment Success Rate, and Recovery Effectiveness from recorded events."""
    start_dt, end_dt = _resolve_window(start_date, end_date)
    owner_id = None if current_user.role == UserRole.ADMINISTRATOR else current_user.id
    return compute_reliability_report(db=db, window_start=start_dt, window_end=end_dt, owner_id=owner_id)
