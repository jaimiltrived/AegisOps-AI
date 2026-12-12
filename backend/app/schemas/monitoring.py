from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class ContainerMetricItem(BaseModel):
    container_id: str
    name: str
    image: str
    status: str
    health: str
    cpu_percent: Optional[float] = None
    memory_usage_mb: Optional[float] = None
    memory_limit_mb: Optional[float] = None
    memory_percent: Optional[float] = None
    restart_count: int = 0


class DockerMonitoringResponse(BaseModel):
    available: bool
    error: Optional[str] = None
    collected_at: datetime
    containers: List[ContainerMetricItem]


class PrometheusMetricValue(BaseModel):
    metric_name: str
    value: Optional[float] = None
    unit: str
    available: bool
    error: Optional[str] = None


class PrometheusOverviewResponse(BaseModel):
    available: bool
    prometheus_url: str
    error: Optional[str] = None
    cpu_usage_percent: Optional[float] = None
    memory_usage_percent: Optional[float] = None
    up_targets: Optional[int] = None
    collected_at: datetime


class MetricSnapshotResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    application_id: Optional[str]
    source: str
    target_name: str
    metric_name: str
    metric_value: float
    unit: str
    recorded_at: datetime


class AlertRuleCreateRequest(BaseModel):
    project_id: Optional[str] = None
    name: str = Field(min_length=2, max_length=150)
    metric_type: str = Field(
        pattern=r"^(cpu_percent|memory_percent|app_unavailable|http_error_rate|container_restarts)$"
    )
    operator: str = Field(default="gt", pattern=r"^(gt|lt|eq)$")
    threshold: float
    severity: str = Field(default="High", pattern=r"^(Critical|High|Medium|Low)$")
    enabled: bool = True


class AlertRuleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: Optional[str]
    name: str
    metric_type: str
    operator: str
    threshold: float
    severity: str
    enabled: bool
    created_at: datetime


class AlertResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    rule_id: Optional[str]
    project_id: Optional[str]
    application_id: Optional[str]
    title: str
    severity: str
    status: str
    source: str
    evidence: Optional[str]
    triggered_at: datetime
    resolved_at: Optional[datetime]


class MonitoringOverviewResponse(BaseModel):
    total_projects: int
    total_applications: int
    healthy_applications: int
    unhealthy_applications: int
    unknown_applications: int
    active_alerts: int
    docker_available: bool
    docker_error: Optional[str] = None
    container_count: Optional[int] = None
    prometheus_available: bool
    prometheus_error: Optional[str] = None
    cpu_usage_percent: Optional[float] = None
    memory_usage_percent: Optional[float] = None
    collected_at: datetime
