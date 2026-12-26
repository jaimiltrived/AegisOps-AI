from typing import Optional

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.models.user import User
from app.services.k8s_monitor import K8sEventsResponse, K8sPodsResponse, KubernetesService

router = APIRouter(prefix="/k8s", tags=["Kubernetes Monitoring"])


def get_k8s_service() -> KubernetesService:
    return KubernetesService()


@router.get("/pods", response_model=K8sPodsResponse)
def list_k8s_pods(
    namespace: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    k8s_svc: KubernetesService = Depends(get_k8s_service),
):
    """List Kubernetes pods, readiness, and restart counts for a namespace."""
    return k8s_svc.list_pods(namespace=namespace)


@router.get("/events", response_model=K8sEventsResponse)
def list_k8s_events(
    namespace: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    k8s_svc: KubernetesService = Depends(get_k8s_service),
):
    """Collect Kubernetes namespace events for incident correlation."""
    return k8s_svc.list_events(namespace=namespace)
