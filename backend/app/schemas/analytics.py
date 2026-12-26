from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class ResourceTrendPoint(BaseModel):
    recorded_at: datetime
    target_name: str
    value: float
    unit: str


class TargetResourceSummary(BaseModel):
    target_name: str
    cpu_avg_percent: Optional[float] = None
    memory_avg_percent: Optional[float] = None
    storage_avg_percent: Optional[float] = None
    sample_count: int
    classification: str  # "idle" | "over_provisioned" | "normal" | "high_utilization" | "no_telemetry"
    recommendation: str


class ResourceIntelligenceResponse(BaseModel):
    window_hours: int
    telemetry_available: bool
    cpu_avg_percent: Optional[float] = None
    memory_avg_percent: Optional[float] = None
    storage_avg_percent: Optional[float] = None
    total_snapshots: int
    cpu_trends: List[ResourceTrendPoint] = []
    memory_trends: List[ResourceTrendPoint] = []
    storage_trends: List[ResourceTrendPoint] = []
    targets: List[TargetResourceSummary] = []
    notes: str


class CostAssumptions(BaseModel):
    cpu_hourly_rate_usd: float = Field(default=0.04, ge=0.0)
    memory_gb_hourly_rate_usd: float = Field(default=0.01, ge=0.0)
    storage_gb_monthly_rate_usd: float = Field(default=0.10, ge=0.0)
    assumed_cpu_cores: float = Field(default=2.0, gt=0.0)
    assumed_memory_gb: float = Field(default=4.0, gt=0.0)
    assumed_storage_gb: float = Field(default=20.0, gt=0.0)


class CostEstimateResponse(BaseModel):
    is_estimate: bool = True
    billing_source: str = "local_configurable_assumptions"
    disclaimer: str
    assumptions: CostAssumptions
    estimated_cpu_monthly_usd: Optional[float] = None
    estimated_memory_monthly_usd: Optional[float] = None
    estimated_storage_monthly_usd: Optional[float] = None
    estimated_total_monthly_usd: Optional[float] = None
    potential_monthly_savings_usd: Optional[float] = None
    recommendations: List[str] = []


class ReliabilityFormulaDoc(BaseModel):
    metric: str
    formula: str
    missing_data_rule: str


class ReliabilityReportResponse(BaseModel):
    window_start: datetime
    window_end: datetime
    total_incidents: int
    resolved_incidents: int
    mttd_seconds: Optional[float] = None
    mttr_seconds: Optional[float] = None
    incident_frequency_per_day: float
    total_deployments: int
    successful_deployments: int
    deployment_success_rate_percent: Optional[float] = None
    total_recovery_executions: int
    successful_recovery_executions: int
    recovery_success_rate_percent: Optional[float] = None
    recovery_effectiveness_percent: Optional[float] = None
    formulas: List[ReliabilityFormulaDoc] = []


class ReportsOverviewResponse(BaseModel):
    total_projects: int
    total_applications: int
    total_incidents: int
    open_incidents: int
    total_deployments: int
    total_security_scans: int
    reliability: ReliabilityReportResponse
