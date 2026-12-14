from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.v1.projects import _get_authorized_project
from app.core.database import get_db
from app.models.monitoring import Application, Project
from app.models.user import User, UserRole
from app.schemas.projects import ApplicationCreateRequest, ApplicationResponse, ApplicationUpdateRequest
from app.services.health_checker import check_application_health

router = APIRouter(prefix="/applications", tags=["Applications"])


def _get_authorized_app(
    application_id: str, current_user: User, db: Session, require_write: bool = False
) -> Application:
    app = db.query(Application).filter(Application.id == application_id).first()
    if not app:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")
    _get_authorized_project(app.project_id, current_user, db, require_write=require_write)
    return app


@router.get("", response_model=List[ApplicationResponse])
def list_applications(
    project_id: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List applications across authorized projects (optionally filtered by project_id)."""
    query = db.query(Application).join(Project, Application.project_id == Project.id)
    if current_user.role != UserRole.ADMINISTRATOR:
        query = query.filter(Project.owner_id == current_user.id)
    if project_id:
        query = query.filter(Application.project_id == project_id)
    return query.order_by(Application.created_at.desc()).all()


@router.post("", response_model=ApplicationResponse, status_code=status.HTTP_201_CREATED)
def create_application(
    payload: ApplicationCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Register a new monitored application under an authorized project."""
    _get_authorized_project(payload.project_id, current_user, db, require_write=True)
    app = Application(
        project_id=payload.project_id,
        name=payload.name.strip(),
        description=payload.description,
        environment=payload.environment,
        health_check_url=payload.health_check_url,
        monitoring_interval_seconds=payload.monitoring_interval_seconds,
    )
    db.add(app)
    db.commit()
    db.refresh(app)
    return app


@router.get("/{application_id}", response_model=ApplicationResponse)
def get_application(
    application_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _get_authorized_app(application_id, current_user, db)


@router.put("/{application_id}", response_model=ApplicationResponse)
def update_application(
    application_id: str,
    payload: ApplicationUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app = _get_authorized_app(application_id, current_user, db, require_write=True)
    if payload.name is not None:
        app.name = payload.name.strip()
    if payload.description is not None:
        app.description = payload.description
    if payload.environment is not None:
        app.environment = payload.environment
    if payload.health_check_url is not None:
        app.health_check_url = payload.health_check_url
    if payload.monitoring_interval_seconds is not None:
        app.monitoring_interval_seconds = payload.monitoring_interval_seconds
    db.commit()
    db.refresh(app)
    return app


@router.delete("/{application_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_application(
    application_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app = _get_authorized_app(application_id, current_user, db, require_write=True)
    db.delete(app)
    db.commit()
    return None


@router.post("/{application_id}/check", response_model=ApplicationResponse)
async def trigger_health_check(
    application_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Execute an immediate HTTP health check for this application."""
    app = _get_authorized_app(application_id, current_user, db)
    if not app.health_check_url:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Application has no health_check_url configured",
        )
    return await check_application_health(db, app)
