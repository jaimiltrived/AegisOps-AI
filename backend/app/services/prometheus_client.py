from datetime import datetime, timezone
from typing import Any, Dict, Optional

import httpx

from app.core.config import get_settings
from app.schemas.monitoring import PrometheusOverviewResponse


class PrometheusService:
    """Read-only Prometheus HTTP API query service."""

    def __init__(self, base_url: Optional[str] = None, timeout: float = 3.0):
        settings = get_settings()
        self.base_url = (base_url or settings.PROMETHEUS_URL).rstrip("/")
        self.timeout = timeout

    def _parse_scalar_result(self, payload: Dict[str, Any]) -> Optional[float]:
        """Extract numeric value from a Prometheus instant query JSON response."""
        try:
            if payload.get("status") != "success":
                return None
            results = payload.get("data", {}).get("result", [])
            if not results:
                return None
            value_pair = results[0].get("value", [])
            if len(value_pair) < 2:
                return None
            return round(float(value_pair[1]), 2)
        except (IndexError, TypeError, ValueError):
            return None

    def query_instant(self, promql: str) -> tuple[bool, Optional[float], Optional[str]]:
        """Execute an instant PromQL query and return (available, value, error)."""
        try:
            with httpx.Client(timeout=self.timeout) as client:
                res = client.get(
                    f"{self.base_url}/api/v1/query",
                    params={"query": promql},
                )
                res.raise_for_status()
                val = self._parse_scalar_result(res.json())
                return True, val, None
        except Exception as exc:
            return False, None, f"Prometheus unavailable: {exc}"

    def get_overview(self) -> PrometheusOverviewResponse:
        """Query aggregate CPU, memory, and target availability from Prometheus."""
        collected_at = datetime.now(timezone.utc)

        cpu_ok, cpu_val, cpu_err = self.query_instant(
            '100 - (avg(rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100)'
        )
        if not cpu_ok:
            return PrometheusOverviewResponse(
                available=False,
                prometheus_url=self.base_url,
                error=cpu_err,
                collected_at=collected_at,
            )

        if cpu_val is None:
            _, cpu_val, _ = self.query_instant(
                "avg(rate(process_cpu_seconds_total[1m])) * 100"
            )

        _, mem_val, _ = self.query_instant(
            "(1 - (node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)) * 100"
        )
        if mem_val is None:
            _, mem_val, _ = self.query_instant(
                "(avg(go_memstats_heap_alloc_bytes) / avg(go_memstats_heap_sys_bytes)) * 100"
            )

        _, up_val, _ = self.query_instant("count(up == 1)")

        return PrometheusOverviewResponse(
            available=True,
            prometheus_url=self.base_url,
            error=None,
            cpu_usage_percent=cpu_val,
            memory_usage_percent=mem_val,
            up_targets=int(up_val) if up_val is not None else None,
            collected_at=collected_at,
        )
