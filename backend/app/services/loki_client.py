from datetime import datetime, timedelta, timezone
from typing import List, Optional

import httpx

from app.core.config import get_settings
from app.schemas.incidents import LokiLogEntry, LokiQueryResponse


class LokiService:
    """Read-only Loki HTTP API client for querying application and container logs."""

    def __init__(self, base_url: Optional[str] = None, timeout: float = 3.0):
        settings = get_settings()
        self.base_url = (base_url or settings.LOKI_URL).rstrip("/")
        self.timeout = timeout

    def query_logs(
        self,
        logql: str = '{job=~".+"}',
        limit: int = 50,
        lookback_minutes: int = 60,
    ) -> LokiQueryResponse:
        """Query Loki /loki/api/v1/query_range and handle unreachable Loki gracefully."""
        end_dt = datetime.now(timezone.utc)
        start_dt = end_dt - timedelta(minutes=lookback_minutes)
        params = {
            "query": logql,
            "limit": min(limit, 200),
            "start": str(int(start_dt.timestamp() * 1_000_000_000)),
            "end": str(int(end_dt.timestamp() * 1_000_000_000)),
            "direction": "backward",
        }

        try:
            with httpx.Client(timeout=self.timeout) as client:
                res = client.get(f"{self.base_url}/loki/api/v1/query_range", params=params)
                res.raise_for_status()
                payload = res.json()
        except Exception as exc:
            return LokiQueryResponse(
                available=False,
                loki_url=self.base_url,
                query=logql,
                error=f"Loki unavailable: {exc}",
                entries=[],
            )

        entries: List[LokiLogEntry] = []
        streams = payload.get("data", {}).get("result", [])
        for stream in streams:
            labels = stream.get("stream", {}) or {}
            for ts_ns, line in stream.get("values", []):
                try:
                    ts_sec = int(ts_ns) / 1_000_000_000
                    iso_ts = datetime.fromtimestamp(ts_sec, tz=timezone.utc).isoformat()
                except Exception:
                    iso_ts = str(ts_ns)
                entries.append(LokiLogEntry(timestamp=iso_ts, line=line, labels=labels))

        return LokiQueryResponse(
            available=True,
            loki_url=self.base_url,
            query=logql,
            error=None,
            entries=entries[:limit],
        )
