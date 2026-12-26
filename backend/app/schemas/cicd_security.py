from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class DeploymentCreateRequest(BaseModel):
    project_id: str
    application_id: Optional[str] = None
    repository: str = Field(min_length=2, max_length=200)
    branch: str = Field(default="main", max_length=120)
    commit_sha: str = Field(min_length=6, max_length=64)
    image_tag: str = Field(min_length=1, max_length=200)
    environment: str = Field(default="production", pattern=r"^(production|staging|development)$")
    build_status: str = Field(default="success", pattern=r"^(pending|success|failed)$")
    deployment_status: str = Field(default="deployed", pattern=r"^(pending|deployed|failed|verified)$")


class DeploymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    application_id: Optional[str]
    repository: str
    branch: str
    commit_sha: str
    image_tag: str
    environment: str
    build_status: str
    deployment_status: str
    health_verified: bool
    deployed_at: datetime
    created_at: datetime


class SecurityScanCreateRequest(BaseModel):
    project_id: str
    application_id: Optional[str] = None
    target: str = Field(min_length=1, max_length=250)
    scan_type: str = Field(
        default="container_image",
        pattern=r"^(container_image|dependency|config|iac|secret)$",
    )


class VulnerabilityResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    scan_id: str
    vulnerability_id: str
    package_name: str
    installed_version: str
    fixed_version: Optional[str]
    severity: str
    title: Optional[str]
    is_confirmed_exploitable: bool


class SecurityScanResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    application_id: Optional[str]
    target: str
    scan_type: str
    scanner: str
    status: str
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    error_message: Optional[str]
    scanned_at: datetime
    vulnerabilities: List[VulnerabilityResponse] = []
