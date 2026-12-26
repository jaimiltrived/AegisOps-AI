from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import docker
from docker.errors import DockerException

from app.core.config import get_settings
from app.schemas.monitoring import ContainerMetricItem, DockerMonitoringResponse


def _calculate_cpu_percent(stats: Dict[str, Any]) -> Optional[float]:
    """Compute container CPU percentage from Docker Engine stats payload."""
    try:
        cpu_stats = stats.get("cpu_stats", {})
        precpu_stats = stats.get("precpu_stats", {})
        cpu_delta = cpu_stats["cpu_usage"]["total_usage"] - precpu_stats["cpu_usage"]["total_usage"]
        system_delta = cpu_stats["system_cpu_usage"] - precpu_stats["system_cpu_usage"]
        online_cpus = cpu_stats.get("online_cpus") or len(
            cpu_stats.get("cpu_usage", {}).get("percpu_usage", []) or [1]
        )
        if system_delta > 0 and cpu_delta >= 0:
            return round((cpu_delta / system_delta) * online_cpus * 100.0, 2)
    except (KeyError, TypeError, ZeroDivisionError):
        return None
    return None


def _calculate_memory_metrics(stats: Dict[str, Any]) -> tuple[Optional[float], Optional[float], Optional[float]]:
    """Return (usage_mb, limit_mb, percent) from Docker memory_stats."""
    try:
        mem_stats = stats.get("memory_stats", {})
        usage = mem_stats.get("usage")
        limit = mem_stats.get("limit")
        if usage is None or limit is None or limit <= 0:
            return None, None, None
        cache = mem_stats.get("stats", {}).get("cache", 0)
        active_usage = max(0, usage - cache)
        usage_mb = round(active_usage / (1024 * 1024), 2)
        limit_mb = round(limit / (1024 * 1024), 2)
        percent = round((active_usage / limit) * 100.0, 2)
        return usage_mb, limit_mb, percent
    except (TypeError, ZeroDivisionError):
        return None, None, None


class DockerMonitorService:
    """Restricted read-only Docker Engine monitoring adapter."""

    def __init__(self, client_factory=None):
        self._client_factory = client_factory

    def _get_client(self):
        if self._client_factory is not None:
            return self._client_factory()
        settings = get_settings()
        if settings.DOCKER_HOST:
            return docker.DockerClient(base_url=settings.DOCKER_HOST, timeout=3)
        return docker.from_env(timeout=3)

    def collect_containers(self) -> DockerMonitoringResponse:
        """List local containers and read-only resource stats, handling daemon unavailability gracefully."""
        collected_at = datetime.now(timezone.utc)
        try:
            client = self._get_client()
            client.ping()
            raw_containers = client.containers.list(all=True)
        except (DockerException, Exception) as exc:
            return DockerMonitoringResponse(
                available=False,
                error=f"Docker daemon unavailable: {exc}",
                collected_at=collected_at,
                containers=[],
            )

        items: List[ContainerMetricItem] = []
        for container in raw_containers:
            attrs = getattr(container, "attrs", {}) or {}
            state = attrs.get("State", {}) or {}
            health_info = state.get("Health", {}) or {}
            health_status = health_info.get("Status") or ("running" if container.status == "running" else "none")
            restart_count = int(attrs.get("RestartCount", 0) or 0)

            cpu_percent: Optional[float] = None
            mem_usage_mb: Optional[float] = None
            mem_limit_mb: Optional[float] = None
            mem_percent: Optional[float] = None

            if container.status == "running":
                try:
                    stats = container.stats(stream=False)
                    cpu_percent = _calculate_cpu_percent(stats)
                    mem_usage_mb, mem_limit_mb, mem_percent = _calculate_memory_metrics(stats)
                except Exception:
                    pass

            image_name = attrs.get("Config", {}).get("Image")
            if not image_name:
                try:
                    image_tags = getattr(container.image, "tags", None) or []
                    image_name = image_tags[0] if image_tags else str(getattr(container.image, "id", "unknown"))[:19]
                except Exception:
                    image_name = str(attrs.get("Image", "unknown"))[:19]

            items.append(
                ContainerMetricItem(
                    container_id=container.short_id,
                    name=container.name,
                    image=image_name,
                    status=container.status,
                    health=health_status,
                    cpu_percent=cpu_percent,
                    memory_usage_mb=mem_usage_mb,
                    memory_limit_mb=mem_limit_mb,
                    memory_percent=mem_percent,
                    restart_count=restart_count,
                )
            )

        return DockerMonitoringResponse(
            available=True,
            error=None,
            collected_at=collected_at,
            containers=items,
        )
