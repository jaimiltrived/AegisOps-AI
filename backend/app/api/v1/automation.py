import json
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.automation import (
    AutomationEvent,
    AutomationExecution,
    AutomationRule,
    ScheduledJob,
)
from app.models.monitoring import Project
from app.models.user import AuditLog, User, UserRole
from app.schemas.automation import (
    AutomationControlResponse,
    AutomationEventResponse,
    AutomationExecutionResponse,
    AutomationOverviewResponse,
    AutomationRuleCreateRequest,
    AutomationRuleResponse,
    AutomationRuleTestRequest,
    AutomationRuleUpdateRequest,
    ScheduledJobCreateRequest,
    ScheduledJobResponse,
)
from app.services.automation_engine import (
    emit_and_process_event,
    ensure_default_automation_setup,
    get_automation_control,
    run_scheduled_job,
)

router = APIRouter(prefix="/automation", tags=["Automation"])


def _require_operator(current_user: User) -> None:
    if current_user.role in {UserRole.VIEWER}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Viewers cannot modify automation rules or controls",
        )


def _require_admin_or_devops(current_user: User) -> None:
    if current_user.role not in {UserRole.ADMINISTRATOR, UserRole.DEVOPS_ENGINEER}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator or DevOps Engineer role required",
        )


def _authorize_project(project_id: Optional[str], current_user: User, db: Session) -> None:
    if not project_id:
        return
    proj = db.query(Project).filter(Project.id == project_id).first()
    if not proj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    if current_user.role != UserRole.ADMINISTRATOR and proj.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this project",
        )


@router.get("/overview", response_model=AutomationOverviewResponse)
def get_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ensure_default_automation_setup(db)
    control = get_automation_control(db)
    rules = db.query(AutomationRule).all()
    executions = db.query(AutomationExecution).all()
    jobs = db.query(ScheduledJob).all()

    return AutomationOverviewResponse(
        control=control,
        total_rules=len(rules),
        active_rules=sum(1 for r in rules if r.enabled and not r.paused),
        paused_rules=sum(1 for r in rules if r.paused),
        total_executions=len(executions),
        completed_executions=sum(1 for e in executions if e.status == "completed"),
        waiting_approval_executions=sum(1 for e in executions if e.status == "waiting_approval"),
        failed_executions=sum(1 for e in executions if e.status == "failed"),
        skipped_executions=sum(1 for e in executions if e.status == "skipped"),
        scheduled_jobs_count=len(jobs),
        enabled_jobs_count=sum(1 for j in jobs if j.enabled),
    )


@router.get("/rules", response_model=List[AutomationRuleResponse])
def list_rules(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ensure_default_automation_setup(db)
    return db.query(AutomationRule).order_by(AutomationRule.created_at.desc()).all()


@router.post("/rules", response_model=AutomationRuleResponse, status_code=status.HTTP_201_CREATED)
def create_rule(
    payload: AutomationRuleCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_operator(current_user)
    _authorize_project(payload.project_id, current_user, db)

    rule = AutomationRule(
        project_id=payload.project_id,
        created_by_id=current_user.id,
        name=payload.name.strip(),
        description=payload.description,
        enabled=payload.enabled,
        trigger_event=payload.trigger_event,
        conditions_json=json.dumps(payload.conditions),
        actions_json=json.dumps(payload.actions),
        risk_level=payload.risk_level,
        approval_policy=payload.approval_policy,
        cooldown_seconds=payload.cooldown_seconds,
        timeout_seconds=payload.timeout_seconds,
        max_retries=payload.max_retries,
    )
    db.add(rule)
    db.add(
        AuditLog(
            user_id=current_user.id,
            action="automation_rule_created",
            resource_type="automation_rule",
            resource_id=rule.id,
            details=f"name={rule.name}, trigger={rule.trigger_event}",
        )
    )
    db.commit()
    db.refresh(rule)
    return rule


@router.put("/rules/{rule_id}", response_model=AutomationRuleResponse)
def update_rule(
    rule_id: str,
    payload: AutomationRuleUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_operator(current_user)
    rule = db.query(AutomationRule).filter(AutomationRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Automation rule not found")
    _authorize_project(rule.project_id, current_user, db)

    if payload.name is not None:
        rule.name = payload.name.strip()
    if payload.description is not None:
        rule.description = payload.description
    if payload.enabled is not None:
        rule.enabled = payload.enabled
    if payload.paused is not None:
        rule.paused = payload.paused
    if payload.conditions is not None:
        rule.conditions_json = json.dumps(payload.conditions)
    if payload.actions is not None:
        rule.actions_json = json.dumps(payload.actions)
    if payload.risk_level is not None:
        rule.risk_level = payload.risk_level
    if payload.approval_policy is not None:
        rule.approval_policy = payload.approval_policy
    if payload.cooldown_seconds is not None:
        rule.cooldown_seconds = payload.cooldown_seconds
    if payload.timeout_seconds is not None:
        rule.timeout_seconds = payload.timeout_seconds
    if payload.max_retries is not None:
        rule.max_retries = payload.max_retries

    db.commit()
    db.refresh(rule)
    return rule


@router.post("/rules/{rule_id}/toggle", response_model=AutomationRuleResponse)
def toggle_rule(
    rule_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_operator(current_user)
    rule = db.query(AutomationRule).filter(AutomationRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Automation rule not found")
    _authorize_project(rule.project_id, current_user, db)
    rule.enabled = not rule.enabled
    db.commit()
    db.refresh(rule)
    return rule


@router.post("/rules/{rule_id}/pause", response_model=AutomationRuleResponse)
def pause_rule(
    rule_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_operator(current_user)
    rule = db.query(AutomationRule).filter(AutomationRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Automation rule not found")
    _authorize_project(rule.project_id, current_user, db)
    rule.paused = not rule.paused
    db.commit()
    db.refresh(rule)
    return rule


@router.post("/rules/{rule_id}/test", response_model=List[AutomationExecutionResponse])
def test_rule(
    rule_id: str,
    payload: AutomationRuleTestRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_operator(current_user)
    rule = db.query(AutomationRule).filter(AutomationRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Automation rule not found")
    _authorize_project(rule.project_id, current_user, db)

    _, executions = emit_and_process_event(
        db=db,
        event_type=rule.trigger_event,
        source="manual_test",
        payload=payload.payload,
        project_id=rule.project_id,
        dry_run=payload.dry_run,
        actor_user_id=current_user.id,
    )
    return executions


@router.delete("/rules/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_rule(
    rule_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_operator(current_user)
    rule = db.query(AutomationRule).filter(AutomationRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Automation rule not found")
    _authorize_project(rule.project_id, current_user, db)
    db.delete(rule)
    db.commit()
    return None


@router.get("/executions", response_model=List[AutomationExecutionResponse])
def list_executions(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(AutomationExecution)
    if status_filter:
        q = q.filter(AutomationExecution.status == status_filter)
    return q.order_by(AutomationExecution.started_at.desc()).limit(limit).all()


@router.get("/events", response_model=List[AutomationEventResponse])
def list_events(
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return db.query(AutomationEvent).order_by(AutomationEvent.created_at.desc()).limit(limit).all()


@router.get("/jobs", response_model=List[ScheduledJobResponse])
def list_jobs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ensure_default_automation_setup(db)
    return db.query(ScheduledJob).order_by(ScheduledJob.created_at.asc()).all()


@router.post("/jobs", response_model=ScheduledJobResponse, status_code=status.HTTP_201_CREATED)
def create_job(
    payload: ScheduledJobCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_admin_or_devops(current_user)
    _authorize_project(payload.project_id, current_user, db)
    job = ScheduledJob(
        project_id=payload.project_id,
        name=payload.name.strip(),
        job_type=payload.job_type,
        interval_seconds=payload.interval_seconds,
        enabled=payload.enabled,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


@router.post("/jobs/{job_id}/run", response_model=ScheduledJobResponse)
def trigger_job_now(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_operator(current_user)
    job = db.query(ScheduledJob).filter(ScheduledJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheduled job not found")
    return run_scheduled_job(db, job)


@router.post("/jobs/{job_id}/toggle", response_model=ScheduledJobResponse)
def toggle_job(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_operator(current_user)
    job = db.query(ScheduledJob).filter(ScheduledJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheduled job not found")
    job.enabled = not job.enabled
    db.commit()
    db.refresh(job)
    return job


@router.post("/control/emergency-stop", response_model=AutomationControlResponse)
def toggle_emergency_stop(
    enabled: bool = Query(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_admin_or_devops(current_user)
    control = get_automation_control(db)
    control.emergency_stop = enabled
    control.updated_by_id = current_user.id
    db.add(
        AuditLog(
            user_id=current_user.id,
            action="automation_emergency_stop",
            resource_type="automation_control",
            resource_id="global",
            details=f"emergency_stop={enabled}",
        )
    )
    db.commit()
    db.refresh(control)
    return control


@router.post("/control/pause", response_model=AutomationControlResponse)
def toggle_global_pause(
    paused: bool = Query(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_admin_or_devops(current_user)
    control = get_automation_control(db)
    control.global_paused = paused
    control.updated_by_id = current_user.id
    db.commit()
    db.refresh(control)
    return control
