from datetime import datetime
from typing import List
from pydantic import BaseModel


class MetricPoint(BaseModel):
    timestamp: str
    cpu_percent: float
    memory_percent: float
    requests_per_min: int


class DemoServicePreview(BaseModel):
    name: str
    environment: str
    status: str
    uptime_percent: float
    is_demo: bool = True


class DashboardOverviewResponse(BaseModel):
    phase: str
    backend_status: str
    database_status: str
    authenticated_user_count: int
    recent_audit_events: int
    demo_mode: bool
    demo_notice: str
    demo_metrics_series: List[MetricPoint]
    demo_services: List[DemoServicePreview]
    generated_at: datetime
