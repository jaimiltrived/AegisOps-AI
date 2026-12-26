import json
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.v1.projects import _get_authorized_project
from app.core.database import get_db
from app.models.incident import Incident, IncidentEvent, IncidentEvidence
from app.models.monitoring import Application, MetricSnapshot, Project
from app.models.user import User, UserRole
from app.schemas.incidents import (
    IncidentCreateRequest,
    IncidentDetailResponse,
    IncidentEventResponse,
    IncidentNoteRequest,
    IncidentResponse,
    IncidentStatusUpdateRequest,
    LokiQueryResponse,
)
from app.services.loki_client import LokiService
from app.services.notifications import notify_project_owner

router = APIRouter(prefix="/incidents", tags=["Incidents"])

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "Detected": {"Investigating", "Identified", "Awaiting Approval", "Resolved", "Closed"},
    "Investigating": {"Identified", "Awaiting Approval", "Recovering", "Resolved", "Failed", "Closed"},
    "Identified": {"Awaiting Approval", "Recovering", "Resolved", "Failed", "Closed"},
    "Awaiting Approval": {"Recovering", "Resolved", "Failed", "Closed"},
    "Recovering": {"Resolved", "Failed", "Closed"},
    "Failed": {"Investigating", "Awaiting Approval", "Recovering", "Resolved", "Closed"},
    "Resolved": {"Closed", "Investigating"},
    "Closed": set(),
}


def get_loki_service() -> LokiService:
    return LokiService()


def _get_authorized_incident(
    incident_id: str, current_user: User, db: Session, require_write: bool = False
) -> Incident:
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found")
    _get_authorized_project(incident.project_id, current_user, db, require_write=require_write)
    return incident


@router.get("", response_model=List[IncidentResponse])
def list_incidents(
    project_id: Optional[str] = None,
    status_filter: Optional[str] = None,
    severity: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List incidents for authorized projects with optional status and severity filters."""
    query = db.query(Incident).join(Project, Incident.project_id == Project.id)
    if current_user.role != UserRole.ADMINISTRATOR:
        query = query.filter(Project.owner_id == current_user.id)
    if project_id:
        query = query.filter(Incident.project_id == project_id)
    if status_filter:
        query = query.filter(Incident.status == status_filter)
    if severity:
        query = query.filter(Incident.severity == severity)
    return query.order_by(Incident.first_detected_at.desc()).all()


@router.post("", response_model=IncidentDetailResponse, status_code=status.HTTP_201_CREATED)
def create_incident(
    payload: IncidentCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a new incident and record its initial detection event in the timeline."""
    _get_authorized_project(payload.project_id, current_user, db, require_write=True)

    incident = Incident(
        project_id=payload.project_id,
        application_id=payload.application_id,
        alert_id=payload.alert_id,
        title=payload.title.strip(),
        description=payload.description,
        severity=payload.severity,
        status="Detected",
        detection_source=payload.detection_source,
    )
    db.add(incident)
    db.flush()

    db.add(
        IncidentEvent(
            incident_id=incident.id,
            actor_id=current_user.id,
            event_type="created",
            message=f"Incident detected ({payload.severity}) via {payload.detection_source}",
        )
    )
    notify_project_owner(
        db=db,
        project_id=incident.project_id,
        category="incident",
        severity=incident.severity,
        title=f"Incident Created: {incident.title}",
        message=f"Reported via {incident.detection_source}.",
        resource_type="incident",
        resource_id=incident.id,
    )
    db.commit()
    db.refresh(incident)
    return incident


@router.get("/logs/query", response_model=LokiQueryResponse)
def query_loki_logs(
    query: str = '{job=~".+"}',
    limit: int = 50,
    lookback_minutes: int = 60,
    current_user: User = Depends(get_current_user),
    loki_svc: LokiService = Depends(get_loki_service),
):
    """Query Loki logs directly for investigation."""
    return loki_svc.query_logs(logql=query, limit=limit, lookback_minutes=lookback_minutes)


@router.get("/{incident_id}", response_model=IncidentDetailResponse)
def get_incident(
    incident_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _get_authorized_incident(incident_id, current_user, db)


@router.get("/{incident_id}/timeline", response_model=List[IncidentEventResponse])
def get_incident_timeline(
    incident_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    incident = _get_authorized_incident(incident_id, current_user, db)
    return incident.events


@router.patch("/{incident_id}/status", response_model=IncidentDetailResponse)
def update_incident_status(
    incident_id: str,
    payload: IncidentStatusUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    incident = _get_authorized_incident(incident_id, current_user, db, require_write=True)
    old_status = incident.status
    if payload.status != old_status and payload.status not in ALLOWED_TRANSITIONS.get(old_status, set()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid incident status transition from '{old_status}' to '{payload.status}'",
        )
    incident.status = payload.status
    incident.last_updated_at = datetime.now(timezone.utc)
    if payload.status in ("Resolved", "Closed") and incident.resolved_at is None:
        incident.resolved_at = datetime.now(timezone.utc)

    msg = f"Status changed from {old_status} to {payload.status}"
    if payload.note:
        msg = f"{msg}: {payload.note}"

    db.add(
        IncidentEvent(
            incident_id=incident.id,
            actor_id=current_user.id,
            event_type="status_changed",
            message=msg,
        )
    )
    if payload.status == "Resolved":
        notify_project_owner(
            db=db,
            project_id=incident.project_id,
            category="incident",
            severity="Info",
            title=f"Incident Resolved: {incident.title}",
            message=msg,
            resource_type="incident",
            resource_id=incident.id,
        )
    db.commit()
    db.refresh(incident)
    return incident


@router.post("/{incident_id}/notes", response_model=IncidentEventResponse, status_code=status.HTTP_201_CREATED)
def add_incident_note(
    incident_id: str,
    payload: IncidentNoteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    incident = _get_authorized_incident(incident_id, current_user, db, require_write=True)
    event = IncidentEvent(
        incident_id=incident.id,
        actor_id=current_user.id,
        event_type="note_added",
        message=payload.message.strip(),
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


@router.post("/{incident_id}/investigate", response_model=IncidentDetailResponse)
def investigate_incident(
    incident_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    loki_svc: LokiService = Depends(get_loki_service),
):
    """Correlate recent MetricSnapshots and Loki logs into IncidentEvidence."""
    incident = _get_authorized_incident(incident_id, current_user, db, require_write=True)

    # 1. Attach recent metrics
    metric_q = db.query(MetricSnapshot)
    app_name = None
    if incident.application_id:
        metric_q = metric_q.filter(MetricSnapshot.application_id == incident.application_id)
        app_obj = db.query(Application).filter(Application.id == incident.application_id).first()
        app_name = app_obj.name if app_obj else None

    recent_metrics = metric_q.order_by(MetricSnapshot.recorded_at.desc()).limit(10).all()
    if recent_metrics:
        metric_payload = [
            {
                "metric_name": m.metric_name,
                "value": m.metric_value,
                "unit": m.unit,
                "target": m.target_name,
                "recorded_at": m.recorded_at.isoformat(),
            }
            for m in recent_metrics
        ]
        db.add(
            IncidentEvidence(
                incident_id=incident.id,
                evidence_type="metric",
                source="metric_snapshots",
                summary=f"Correlated {len(recent_metrics)} recent metric snapshots",
                payload_json=json.dumps(metric_payload),
            )
        )

    # 2. Query Loki logs
    logql = f'{{app="{app_name}"}}' if app_name else '{job=~".+"}'
    loki_res = loki_svc.query_logs(logql=logql, limit=30, lookback_minutes=60)
    if loki_res.available:
        db.add(
            IncidentEvidence(
                incident_id=incident.id,
                evidence_type="log",
                source="loki",
                summary=f"Collected {len(loki_res.entries)} Loki log entries for {logql}",
                payload_json=json.dumps([e.model_dump() for e in loki_res.entries]),
            )
        )
        timeline_msg = f"Investigation ran: {len(recent_metrics)} metrics & {len(loki_res.entries)} Loki logs attached."
    else:
        db.add(
            IncidentEvidence(
                incident_id=incident.id,
                evidence_type="log",
                source="loki",
                summary="Loki log collection unavailable",
                payload_json=json.dumps({"available": False, "error": loki_res.error, "query": logql}),
            )
        )
        timeline_msg = f"Investigation ran: {len(recent_metrics)} metrics attached; Loki unavailable."

    if incident.status == "Detected":
        incident.status = "Investigating"
    incident.last_updated_at = datetime.now(timezone.utc)

    db.add(
        IncidentEvent(
            incident_id=incident.id,
            actor_id=current_user.id,
            event_type="evidence_added",
            message=timeline_msg,
        )
    )
    db.commit()
    db.refresh(incident)
    return incident
