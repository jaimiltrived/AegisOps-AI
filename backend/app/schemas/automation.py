from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field

ALLOWED_TRIGGER_EVENTS = {
    "app_health_failed",
    "metric_threshold_breached",
    "incident_created",
    "incident_severity_changed",
    "security_finding",
    "deployment_failed",
    "k8s_pod_failed",
    "recovery_completed",
}

ALLOWED_AUTOMATION_ACTIONS = {
    "collect_evidence",
    "run_ai_rca",
    "notify_owner",
    "propose_recovery",
}

ALLOWED_JOB_TYPES = {
    "health_check",
    "security_scan",
    "k8s_check",
    "stale_incident_check",
    "daily_summary",
    "weekly_report",
}


class AutomationRuleCreateRequest(BaseModel):
    project_id: Optional[str] = None
    name: str = Field(min_length=2, max_length=160)
    description: Optional[str] = Field(default=None, max_length=1000)
    enabled: bool = True
    trigger_event: Literal[
        "app_health_failed",
        "metric_threshold_breached",
        "incident_created",
        "incident_severity_changed",
        "security_finding",
        "deployment_failed",
        "k8s_pod_failed",
        "recovery_completed",
    ]
    conditions: Dict[str, Any] = Field(default_factory=dict)
    actions: List[
        Literal["collect_evidence", "run_ai_rca", "notify_owner", "propose_recovery"]
    ] = Field(min_length=1)
    risk_level: Literal["low", "medium", "high"] = "medium"
    approval_policy: Literal["require_approval", "auto_low_risk"] = "require_approval"
    cooldown_seconds: int = Field(default=300, ge=0, le=86400)
    timeout_seconds: int = Field(default=60, ge=5, le=600)
    max_retries: int = Field(default=1, ge=0, le=5)


class AutomationRuleUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=160)
    description: Optional[str] = Field(default=None, max_length=1000)
    enabled: Optional[bool] = None
    paused: Optional[bool] = None
    conditions: Optional[Dict[str, Any]] = None
    actions: Optional[
        List[Literal["collect_evidence", "run_ai_rca", "notify_owner", "propose_recovery"]]
    ] = None
    risk_level: Optional[Literal["low", "medium", "high"]] = None
    approval_policy: Optional[Literal["require_approval", "auto_low_risk"]] = None
    cooldown_seconds: Optional[int] = Field(default=None, ge=0, le=86400)
    timeout_seconds: Optional[int] = Field(default=None, ge=5, le=600)
    max_retries: Optional[int] = Field(default=None, ge=0, le=5)


class AutomationRuleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: Optional[str]
    created_by_id: Optional[str]
    name: str
    description: Optional[str]
    enabled: bool
    paused: bool
    trigger_event: str
    conditions_json: str
    actions_json: str
    risk_level: str
    approval_policy: str
    cooldown_seconds: int
    timeout_seconds: int
    max_retries: int
    last_triggered_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime


class AutomationRuleTestRequest(BaseModel):
    dry_run: bool = True
    payload: Dict[str, Any] = Field(default_factory=dict)


class AutomationExecutionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    rule_id: str
    event_id: Optional[str]
    project_id: Optional[str]
    status: str
    dry_run: bool
    trigger_reason: str
    steps_json: str
    error_message: Optional[str]
    retry_count: int
    started_at: datetime
    finished_at: Optional[datetime]


class AutomationEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: Optional[str]
    event_type: str
    dedupe_key: Optional[str]
    source: str
    payload_json: str
    status: str
    error_message: Optional[str]
    created_at: datetime
    processed_at: Optional[datetime]


class ScheduledJobCreateRequest(BaseModel):
    project_id: Optional[str] = None
    name: str = Field(min_length=2, max_length=160)
    job_type: Literal[
        "health_check",
        "security_scan",
        "k8s_check",
        "stale_incident_check",
        "daily_summary",
        "weekly_report",
    ]
    interval_seconds: int = Field(default=60, ge=15, le=604800)
    enabled: bool = True


class ScheduledJobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: Optional[str]
    name: str
    job_type: str
    interval_seconds: int
    enabled: bool
    is_running: bool
    last_run_at: Optional[datetime]
    next_run_at: Optional[datetime]
    last_status: Optional[str]
    last_error: Optional[str]
    created_at: datetime
    updated_at: datetime


class AutomationControlResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    emergency_stop: bool
    global_paused: bool
    updated_by_id: Optional[str]
    updated_at: datetime


class AutomationOverviewResponse(BaseModel):
    control: AutomationControlResponse
    total_rules: int
    active_rules: int
    paused_rules: int
    total_executions: int
    completed_executions: int
    waiting_approval_executions: int
    failed_executions: int
    skipped_executions: int
    scheduled_jobs_count: int
    enabled_jobs_count: int
