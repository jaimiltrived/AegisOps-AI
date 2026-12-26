import hashlib
import hmac
from typing import List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.v1.projects import _get_authorized_project
from app.core.config import get_settings
from app.core.database import get_db
from app.models.cicd_security import Deployment, WebhookDelivery
from app.models.incident import Incident, IncidentEvent
from app.models.monitoring import Application, Project
from app.models.user import User, UserRole
from app.schemas.cicd_security import DeploymentCreateRequest, DeploymentResponse
from app.services.health_checker import check_application_health

router = APIRouter(prefix="/deployments", tags=["CI/CD Deployments"])


async def _record_and_verify_deployment(
    payload: DeploymentCreateRequest,
    actor_id: Optional[str],
    db: Session,
) -> Deployment:
    dep = Deployment(
        project_id=payload.project_id,
        application_id=payload.application_id,
        repository=payload.repository,
        branch=payload.branch,
        commit_sha=payload.commit_sha,
        image_tag=payload.image_tag,
        environment=payload.environment,
        build_status=payload.build_status,
        deployment_status=payload.deployment_status,
        health_verified=False,
    )
    db.add(dep)
    db.flush()

    failed_verification = payload.deployment_status == "failed" or payload.build_status == "failed"

    if not failed_verification and payload.application_id:
        app_obj = db.query(Application).filter(Application.id == payload.application_id).first()
        if app_obj and app_obj.health_check_url:
            checked = await check_application_health(db, app_obj)
            if checked.status == "healthy":
                dep.health_verified = True
                dep.deployment_status = "verified"
            else:
                failed_verification = True

    if failed_verification:
        inc = Incident(
            project_id=payload.project_id,
            application_id=payload.application_id,
            title=f"Deployment failure on {payload.repository} ({payload.commit_sha[:7]})",
            description=(
                f"Deployment of image {payload.image_tag} to {payload.environment} failed "
                "build or post-deployment health verification."
            ),
            severity="High",
            status="Detected",
            detection_source="cicd_verification",
            recovery_recommendation="Inspect deployment logs and consider rolling back to the previous healthy release.",
        )
        db.add(inc)
        db.flush()
        db.add(
            IncidentEvent(
                incident_id=inc.id,
                actor_id=actor_id,
                event_type="created",
                message=f"Deployment verification failed for commit {payload.commit_sha[:7]}",
            )
        )

    db.commit()
    db.refresh(dep)
    return dep


@router.get("", response_model=List[DeploymentResponse])
def list_deployments(
    project_id: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Deployment).join(Project, Deployment.project_id == Project.id)
    if current_user.role != UserRole.ADMINISTRATOR:
        query = query.filter(Project.owner_id == current_user.id)
    if project_id:
        query = query.filter(Deployment.project_id == project_id)
    return query.order_by(Deployment.deployed_at.desc()).all()


@router.post("", response_model=DeploymentResponse, status_code=status.HTTP_201_CREATED)
async def create_deployment(
    payload: DeploymentCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _get_authorized_project(payload.project_id, current_user, db, require_write=True)
    return await _record_and_verify_deployment(payload, current_user.id, db)


@router.post("/webhooks/github", response_model=DeploymentResponse, status_code=status.HTTP_201_CREATED)
async def github_deployment_webhook(
    request: Request,
    x_hub_signature_256: Optional[str] = Header(default=None),
    x_github_delivery: Optional[str] = Header(default=None),
    x_github_event: Optional[str] = Header(default="deployment_status"),
    db: Session = Depends(get_db),
):
    """Ingest a GitHub Actions deployment webhook verified via HMAC-SHA256 and delivery ID replay protection."""
    secret = get_settings().GITHUB_WEBHOOK_SECRET
    if not secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GITHUB_WEBHOOK_SECRET is not configured on the server",
        )

    raw_body = await request.body()
    if not x_hub_signature_256 or not x_hub_signature_256.startswith("sha256="):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or malformed X-Hub-Signature-256 header",
        )

    expected_sig = "sha256=" + hmac.new(
        secret.encode("utf-8"), raw_body, hashlib.sha256
    ).hexdigest()
    if not hmac.compare_digest(expected_sig, x_hub_signature_256):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook signature",
        )

    allowed_events = {"deployment", "deployment_status", "workflow_run"}
    if x_github_event not in allowed_events:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported X-GitHub-Event '{x_github_event}'",
        )

    if not x_github_delivery:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing X-GitHub-Delivery header for replay protection",
        )

    existing = db.query(WebhookDelivery).filter(WebhookDelivery.delivery_id == x_github_delivery).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Duplicate webhook delivery ID (replay rejected)",
        )

    payload = DeploymentCreateRequest.model_validate_json(raw_body)
    project = db.query(Project).filter(Project.id == payload.project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target project not found")

    db.add(WebhookDelivery(delivery_id=x_github_delivery, event_type=x_github_event))
    db.flush()

    return await _record_and_verify_deployment(payload, None, db)


@router.get("/{deployment_id}", response_model=DeploymentResponse)
def get_deployment(
    deployment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    dep = db.query(Deployment).filter(Deployment.id == deployment_id).first()
    if not dep:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deployment not found")
    _get_authorized_project(dep.project_id, current_user, db)
    return dep
