from datetime import datetime, timezone
from typing import List, Optional

from kubernetes import client as k8s_client
from kubernetes import config as k8s_config
from pydantic import BaseModel

from app.core.config import get_settings


class K8sPodItem(BaseModel):
    name: str
    namespace: str
    phase: str
    ready: bool
    restart_count: int
    node_name: Optional[str] = None


class K8sEventItem(BaseModel):
    name: str
    namespace: str
    type: str
    reason: str
    message: str
    involved_object: str
    last_timestamp: Optional[str] = None


class K8sPodsResponse(BaseModel):
    available: bool
    namespace: str
    error: Optional[str] = None
    collected_at: datetime
    pods: List[K8sPodItem] = []


class K8sEventsResponse(BaseModel):
    available: bool
    namespace: str
    error: Optional[str] = None
    collected_at: datetime
    events: List[K8sEventItem] = []


class KubernetesService:
    """Read-only Kubernetes monitoring + bounded allowlisted recovery adapter."""

    def __init__(self, core_api_factory=None, apps_api_factory=None):
        self._core_api_factory = core_api_factory
        self._apps_api_factory = apps_api_factory

    def _load_config(self) -> None:
        settings = get_settings()
        if settings.KUBECONFIG_PATH:
            k8s_config.load_kube_config(config_file=settings.KUBECONFIG_PATH)
        else:
            try:
                k8s_config.load_incluster_config()
            except k8s_config.ConfigException:
                k8s_config.load_kube_config()

    def _get_core_v1(self):
        if self._core_api_factory is not None:
            return self._core_api_factory()
        self._load_config()
        return k8s_client.CoreV1Api()

    def _get_apps_v1(self):
        if self._apps_api_factory is not None:
            return self._apps_api_factory()
        self._load_config()
        return k8s_client.AppsV1Api()

    def list_pods(self, namespace: Optional[str] = None) -> K8sPodsResponse:
        ns = namespace or get_settings().K8S_NAMESPACE
        now = datetime.now(timezone.utc)
        try:
            api = self._get_core_v1()
            pod_list = api.list_namespaced_pod(namespace=ns, _request_timeout=3)
        except Exception as exc:
            return K8sPodsResponse(
                available=False,
                namespace=ns,
                error=f"Kubernetes cluster unavailable: {exc}",
                collected_at=now,
                pods=[],
            )

        items: List[K8sPodItem] = []
        for pod in pod_list.items or []:
            statuses = getattr(pod.status, "container_statuses", None) or []
            restarts = sum(int(getattr(cs, "restart_count", 0) or 0) for cs in statuses)
            ready = bool(statuses) and all(bool(getattr(cs, "ready", False)) for cs in statuses)
            items.append(
                K8sPodItem(
                    name=pod.metadata.name,
                    namespace=pod.metadata.namespace or ns,
                    phase=getattr(pod.status, "phase", "Unknown") or "Unknown",
                    ready=ready,
                    restart_count=restarts,
                    node_name=getattr(pod.spec, "node_name", None),
                )
            )

        return K8sPodsResponse(
            available=True,
            namespace=ns,
            error=None,
            collected_at=now,
            pods=items,
        )

    def list_events(self, namespace: Optional[str] = None) -> K8sEventsResponse:
        ns = namespace or get_settings().K8S_NAMESPACE
        now = datetime.now(timezone.utc)
        try:
            api = self._get_core_v1()
            ev_list = api.list_namespaced_event(namespace=ns, _request_timeout=3)
        except Exception as exc:
            return K8sEventsResponse(
                available=False,
                namespace=ns,
                error=f"Kubernetes cluster unavailable: {exc}",
                collected_at=now,
                events=[],
            )

        events: List[K8sEventItem] = []
        for ev in (ev_list.items or [])[:50]:
            ts = getattr(ev, "last_timestamp", None) or getattr(ev, "event_time", None)
            inv = getattr(ev, "involved_object", None)
            obj_ref = f"{getattr(inv, 'kind', 'Object')}/{getattr(inv, 'name', 'unknown')}" if inv else "unknown"
            events.append(
                K8sEventItem(
                    name=ev.metadata.name,
                    namespace=ev.metadata.namespace or ns,
                    type=getattr(ev, "type", "Normal") or "Normal",
                    reason=getattr(ev, "reason", "") or "",
                    message=getattr(ev, "message", "") or "",
                    involved_object=obj_ref,
                    last_timestamp=ts.isoformat() if ts else None,
                )
            )

        return K8sEventsResponse(
            available=True,
            namespace=ns,
            error=None,
            collected_at=now,
            events=events,
        )

    def restart_pod(self, pod_name: str, namespace: str) -> str:
        api = self._get_core_v1()
        api.delete_namespaced_pod(name=pod_name, namespace=namespace, _request_timeout=5)
        return f"Pod '{pod_name}' deleted in namespace '{namespace}' to trigger controller recreation."

    def scale_deployment(self, deployment_name: str, namespace: str, replicas: int) -> str:
        if replicas < 1 or replicas > 10:
            raise ValueError("Replicas must be between 1 and 10")
        api = self._get_apps_v1()
        api.patch_namespaced_deployment_scale(
            name=deployment_name,
            namespace=namespace,
            body={"spec": {"replicas": replicas}},
            _request_timeout=5,
        )
        return f"Deployment '{deployment_name}' in namespace '{namespace}' scaled to {replicas} replicas."
