import re
import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.monitoring import Application, Project
from app.models.user import User, UserRole
from app.schemas.projects import (
    K8sGenerateRequest,
    K8sGenerateResponse,
    ProjectCreateRequest,
    ProjectResponse,
    ProjectUpdateRequest,
)
from app.services.infra_generator import generate_k8s_manifests

router = APIRouter(prefix="/projects", tags=["Projects"])


def _slugify(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "project"
    return f"{base}-{uuid.uuid4().hex[:6]}"


def _get_authorized_project(project_id: str, current_user: User, db: Session, require_write: bool = False) -> Project:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    is_admin = current_user.role == UserRole.ADMINISTRATOR
    is_owner = project.owner_id == current_user.id

    if not is_admin and not is_owner:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this project",
        )
    if require_write and current_user.role == UserRole.VIEWER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Viewers cannot modify projects",
        )
    return project


@router.get("", response_model=List[ProjectResponse])
def list_projects(
    include_archived: bool = False,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List projects owned by the current user (or all projects for Administrators)."""
    query = db.query(Project)
    if current_user.role != UserRole.ADMINISTRATOR:
        query = query.filter(Project.owner_id == current_user.id)
    if not include_archived:
        query = query.filter(Project.is_archived.is_(False))
    return query.order_by(Project.created_at.desc()).all()


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a new project owned by the authenticated user."""
    if current_user.role == UserRole.VIEWER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Viewers cannot create projects",
        )
    project = Project(
        name=payload.name.strip(),
        slug=_slugify(payload.name),
        description=payload.description,
        owner_id=current_user.id,
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _get_authorized_project(project_id, current_user, db)


@router.put("/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: str,
    payload: ProjectUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = _get_authorized_project(project_id, current_user, db, require_write=True)
    if payload.name is not None:
        project.name = payload.name.strip()
    if payload.description is not None:
        project.description = payload.description
    if payload.is_archived is not None:
        project.is_archived = payload.is_archived
    db.commit()
    db.refresh(project)
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = _get_authorized_project(project_id, current_user, db, require_write=True)
    db.delete(project)
    db.commit()
    return None


@router.post("/{project_id}/generate-k8s", response_model=K8sGenerateResponse)
def generate_project_k8s(
    project_id: str,
    payload: K8sGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate Kubernetes Deployment, Service, and Ingress manifests for an authorized project."""
    project = _get_authorized_project(project_id, current_user, db)
    app_query = db.query(Application).filter(Application.project_id == project.id)
    if payload.application_id:
        app_query = app_query.filter(Application.id == payload.application_id)
        apps = app_query.all()
        if not apps:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Application not found in this project",
            )
    else:
        apps = app_query.order_by(Application.created_at.asc()).all()

    return generate_k8s_manifests(project=project, applications=apps, req=payload)
