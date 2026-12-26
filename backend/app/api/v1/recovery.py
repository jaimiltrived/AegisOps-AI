import json
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.api.v1.projects import _get_authorized_project
from app.core.database import get_db
from app.models.monitoring import Application, Project
from app.models.recovery import RecoveryApproval, RecoveryExecution, RecoveryRequest
from app.models.user import AuditLog, User, UserRole
from app.schemas.recovery import (
    EmergencyStopRequest,
    RecoveryActionsCatalogResponse,
    RecoveryCreateRequest,
    RecoveryExecutionResponse,
    RecoveryRequestResponse,
)
from app.services.notifications import create_notification, notify_project_owner
from app.services.recovery_engine import (
    RECOVERY_ACTION_CATALOG,
    RecoveryExecutionEngine,
    emergency_control,
    validate_recovery_target,
)

router = APIRouter(prefix="/recovery", tags=["Self-Healing Recovery"])

APPROVER_ROLES = (UserRole.ADMINISTRATOR, UserRole.PROJECT_OWNER, UserRole.DEVOPS_ENGINEER)


def get_recovery_engine() -> RecoveryExecutionEngine:
    return RecoveryExecutionEngine()


def _get_authorized_recovery_request(
    request_id: str, current_user: User, db: Session
) -> RecoveryRequest:
    req = db.query(RecoveryRequest).filter(RecoveryRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recovery request not found")
    _get_authorized_project(req.project_id, current_user, db)
    return req


@router.get("/actions", response_model=RecoveryActionsCatalogResponse)
def list_recovery_actions(current_user: User = Depends(get_current_user)):
    """Return the allowlisted recovery action catalog and emergency kill-switch status."""
    return RecoveryActionsCatalogResponse(
        emergency_disabled=emergency_control.is_disabled(),
        actions=list(RECOVERY_ACTION_CATALOG.values()),
    )


@router.post("/emergency-stop")
def toggle_emergency_stop(
    payload: EmergencyStopRequest,
    current_user: User = Depends(require_roles(UserRole.ADMINISTRATOR, UserRole.DEVOPS_ENGINEER)),
    db: Session = Depends(get_db),
):
    """Enable or disable the global recovery execution kill switch."""
    emergency_control.set_disabled(payload.disabled)
    db.add(
        AuditLog(
            user_id=current_user.id,
            action="recovery.emergency_stop",
            resource_type="system",
            details=f"emergency_disabled={payload.disabled}",
        )
    )
    db.commit()
    return {"emergency_disabled": emergency_control.is_disabled()}


@router.get("/requests", response_model=List[RecoveryRequestResponse])
def list_recovery_requests(
    project_id: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(RecoveryRequest).join(Project, RecoveryRequest.project_id == Project.id)
    if current_user.role != UserRole.ADMINISTRATOR:
        query = query.filter(Project.owner_id == current_user.id)
    if project_id:
        query = query.filter(RecoveryRequest.project_id == project_id)
    return query.order_by(RecoveryRequest.created_at.desc()).all()


@router.post("/requests", response_model=RecoveryRequestResponse, status_code=status.HTTP_201_CREATED)
def create_recovery_request(
    payload: RecoveryCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a policy-validated recovery request (rejects non-allowlisted actions and duplicates)."""
    _get_authorized_project(payload.project_id, current_user, db, require_write=True)

    catalog_item = RECOVERY_ACTION_CATALOG.get(payload.action_type)
    if not catalog_item:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Action '{payload.action_type}' is not in the allowlisted recovery catalog",
        )

    try:
        validate_recovery_target(payload.target_resource)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    # Enforce project-level resource allowlist for container/Kubernetes mutations
    if payload.action_type in ("restart_docker_container", "restart_k8s_pod", "scale_k8s_deployment") and not payload.dry_run:
        authorized_app = (
            db.query(Application)
            .filter(
                Application.project_id == payload.project_id,
                Application.name == payload.target_resource,
            )
            .first()
        )
        if not authorized_app:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Resource '{payload.target_resource}' is not registered as an authorized application in this project",
            )

    # Prevent duplicate active execution for same target & action
    duplicate = (
        db.query(RecoveryRequest)
        .filter(
            RecoveryRequest.project_id == payload.project_id,
            RecoveryRequest.action_type == payload.action_type,
            RecoveryRequest.target_resource == payload.target_resource,
            RecoveryRequest.execution_status.in_(("pending", "executing")),
            RecoveryRequest.approval_status != "rejected",
        )
        .first()
    )
    if duplicate:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An active recovery request for this target and action already exists",
        )

    requires_approval = catalog_item.requires_approval and not payload.dry_run
    approval_status = "pending_approval" if requires_approval else "auto_approved"

    req = RecoveryRequest(
        project_id=payload.project_id,
        incident_id=payload.incident_id,
        application_id=payload.application_id,
        action_type=payload.action_type,
        target_resource=payload.target_resource,
        parameters_json=json.dumps(payload.parameters),
        requested_by_id=current_user.id,
        requires_approval=requires_approval,
        dry_run=payload.dry_run,
        approval_status=approval_status,
        execution_status="pending",
    )
    db.add(req)
    db.flush()
    db.add(
        AuditLog(
            user_id=current_user.id,
            action="recovery.request.create",
            resource_type="recovery_request",
            resource_id=req.id,
            details=f"action={req.action_type}; target={req.target_resource}; dry_run={req.dry_run}",
        )
    )
    db.commit()
    db.refresh(req)
    return req


@router.post("/requests/{request_id}/approve", response_model=RecoveryRequestResponse)
def approve_recovery_request(
    request_id: str,
    current_user: User = Depends(require_roles(*APPROVER_ROLES)),
    db: Session = Depends(get_db),
):
    req = _get_authorized_recovery_request(request_id, current_user, db)
    if req.requested_by_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Users cannot approve their own recovery requests",
        )
    if req.approval_status != "pending_approval":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot approve request in status '{req.approval_status}'",
        )
    req.approval_status = "approved"
    req.approved_by_id = current_user.id
    req.approved_at = datetime.now(timezone.utc)
    db.add(
        RecoveryApproval(
            request_id=req.id,
            approver_id=current_user.id,
            decision="approved",
        )
    )
    db.add(
        AuditLog(
            user_id=current_user.id,
            action="recovery.request.approve",
            resource_type="recovery_request",
            resource_id=req.id,
        )
    )
    create_notification(
        db=db,
        user_id=req.requested_by_id,
        category="recovery",
        severity="Info",
        title=f"Recovery Approved: {req.action_type}",
        message=f"Approved by {current_user.username} for target '{req.target_resource}'.",
        resource_type="recovery_request",
        resource_id=req.id,
    )
    db.commit()
    db.refresh(req)
    return req


@router.post("/requests/{request_id}/reject", response_model=RecoveryRequestResponse)
def reject_recovery_request(
    request_id: str,
    current_user: User = Depends(require_roles(*APPROVER_ROLES)),
    db: Session = Depends(get_db),
):
    req = _get_authorized_recovery_request(request_id, current_user, db)
    if req.approval_status != "pending_approval":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot reject request in status '{req.approval_status}'",
        )
    req.approval_status = "rejected"
    req.execution_status = "blocked"
    db.add(
        RecoveryApproval(
            request_id=req.id,
            approver_id=current_user.id,
            decision="rejected",
        )
    )
    db.add(
        AuditLog(
            user_id=current_user.id,
            action="recovery.request.reject",
            resource_type="recovery_request",
            resource_id=req.id,
        )
    )
    db.commit()
    db.refresh(req)
    return req


@router.post("/requests/{request_id}/execute", response_model=RecoveryExecutionResponse)
async def execute_recovery_request(
    request_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    engine: RecoveryExecutionEngine = Depends(get_recovery_engine),
):
    req = _get_authorized_recovery_request(request_id, current_user, db)
    if current_user.role == UserRole.VIEWER:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Viewers cannot execute recovery")

    if emergency_control.is_disabled() and not req.dry_run:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Recovery execution is disabled by emergency kill switch",
        )

    if req.approval_status not in ("approved", "auto_approved"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Recovery request requires human approval before execution",
        )

    # Atomic concurrency guard: claim pending -> executing
    claimed = (
        db.query(RecoveryRequest)
        .filter(RecoveryRequest.id == request_id, RecoveryRequest.execution_status == "pending")
        .update({"execution_status": "executing"})
    )
    db.commit()
    if claimed == 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Recovery request has already been claimed or executed",
        )
    db.refresh(req)

    return await engine.execute_request(db=db, req=req, actor_id=current_user.id)


@router.get("/executions", response_model=List[RecoveryExecutionResponse])
def list_recovery_executions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(RecoveryExecution)
        .order_by(RecoveryExecution.started_at.desc())
        .limit(50)
        .all()
    )
