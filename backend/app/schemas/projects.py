from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class ProjectCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: Optional[str] = Field(default=None, max_length=1000)


class ProjectUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    description: Optional[str] = Field(default=None, max_length=1000)
    is_archived: Optional[bool] = None


class ProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    slug: str
    description: Optional[str]
    owner_id: str
    is_archived: bool
    created_at: datetime
    updated_at: datetime


class ApplicationCreateRequest(BaseModel):
    project_id: str
    name: str = Field(min_length=2, max_length=120)
    description: Optional[str] = Field(default=None, max_length=1000)
    environment: str = Field(default="production", pattern=r"^(production|staging|development)$")
    health_check_url: Optional[str] = Field(default=None, max_length=500)
    monitoring_interval_seconds: int = Field(default=30, ge=5, le=3600)


class ApplicationUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    description: Optional[str] = Field(default=None, max_length=1000)
    environment: Optional[str] = Field(default=None, pattern=r"^(production|staging|development)$")
    health_check_url: Optional[str] = Field(default=None, max_length=500)
    monitoring_interval_seconds: Optional[int] = Field(default=None, ge=5, le=3600)


class ApplicationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    name: str
    description: Optional[str]
    environment: str
    health_check_url: Optional[str]
    monitoring_interval_seconds: int
    status: str
    last_checked_at: Optional[datetime]
    last_response_time_ms: Optional[float]
    last_http_status: Optional[int]
    created_at: datetime
    updated_at: datetime


class K8sGenerateRequest(BaseModel):
    application_id: Optional[str] = None
    namespace: str = Field(
        default="default",
        min_length=1,
        max_length=63,
        pattern=r"^[a-z0-9]([-a-z0-9]*[a-z0-9])?$",
    )
    image: str = Field(default="nginx:1.27-alpine", min_length=1, max_length=255)
    replicas: int = Field(default=2, ge=1, le=20)
    port: int = Field(default=8080, ge=1, le=65535)
    enable_ingress: bool = True
    ingress_host: str = Field(default="app.aegisops.local", min_length=1, max_length=253)
    cpu_request: str = Field(default="100m", min_length=1, max_length=20)
    memory_request: str = Field(default="128Mi", min_length=1, max_length=20)
    cpu_limit: str = Field(default="500m", min_length=1, max_length=20)
    memory_limit: str = Field(default="512Mi", min_length=1, max_length=20)


class K8sManifestItem(BaseModel):
    filename: str
    kind: str
    content: str


class K8sGenerateResponse(BaseModel):
    project_id: str
    project_name: str
    namespace: str
    manifests: List[K8sManifestItem]
    combined_yaml: str
