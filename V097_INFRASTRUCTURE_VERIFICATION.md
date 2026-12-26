# AegisOps AI `v0.9.7` — Infrastructure Runtime Validation Report

**Validation Date:** 2026-12-26  
**Host Environment:** Windows 11 with WSL 2 (`docker-desktop`), Docker `29.10.2`, Docker Compose `v5.8.1`, `kubectl v1.36.1`, `kind v0.33.0`, Ollama (`llama3.2:3b`).

---

## 1. Infrastructure Classification Matrix

| Integration | Classification | Live Evidence |
| :--- | :--- | :--- |
| **Docker Compose (7-service stack)** | **LIVE VERIFIED** | `docker compose up --build -d` started `postgres`, `docker-proxy`, `backend`, `frontend`, `prometheus`, `loki`, `demo-app` cleanly (`backend`, `postgres`, `demo-app` all `healthy`). |
| **PostgreSQL 16 + Alembic (`0001`–`0008`)** | **LIVE VERIFIED** | `aegisops-postgres` (`postgres:16-alpine`) healthy; backend applied all 8 Alembic migrations on startup; `/api/v1/health` returned `database: healthy`. |
| **Restricted Docker Socket Proxy** | **LIVE VERIFIED** | `tecnativa/docker-socket-proxy:0.3.0` (`CONTAINERS=1`, `INFO=1`, `PING=1`, `POST=1`, `IMAGES=0`). `GET /api/v1/monitoring/containers` discovered all 7 containers (`available: True`). |
| **Real Docker Container Recovery** | **LIVE VERIFIED** | Injected `503` crash on `aegisops-demo-app` → auto-created Incident `72bf8f39-f746-452e-b2cf-501673f1c16f` → Admin approved → `POST /api/v1/recovery/requests/{id}/execute` restarted `aegisops-demo-app` via `docker-proxy` → post-recovery health check verified `healthy` → Incident `Resolved` + 4 notifications generated. |
| **Trivy (`v0.58.2` in `backend`)** | **LIVE VERIFIED** | `POST /api/v1/security/scans` on `/app/requirements.txt` (`dependency`) completed (`status: completed`, `Critical: 1, High: 5, Medium: 10, Low: 1`). Persisted `trivy_cache` volume. |
| **Prometheus (`v2.55.1`)** | **LIVE VERIFIED** | `GET /api/v1/monitoring/prometheus` returned `available: True` (`http://prometheus:9090`). |
| **Loki (`3.3.2`)** | **LIVE VERIFIED** | `GET /api/v1/incidents/logs/query` returned `available: True` (`http://loki:3100`). |
| **Ollama (`llama3.2:3b`)** | **LIVE VERIFIED** | `POST /api/v1/ai/analyze-incident` returned `status: completed` with structured JSON citing real DB evidence (see `V095_LIVE_VERIFICATION.md`). |
| **Kubernetes (`kind` `v1.37.0`)** | **LIVE VERIFIED** | `kind create cluster --name aegisops` + `sample-web` deployment; `KubernetesService` returned `list_pods` (`available: True`, `('sample-web-f7b9fcbcb-pn44q', 'Running', True)`), `list_events` (`available: True`, `15` events), `scale_deployment` (`2` replicas), and `restart_pod` (`deleted to trigger controller recreation`). |
| **Automated Test Suites** | **AUTOMATED TEST VERIFIED** | Backend `pytest -v`: **32 / 32 passed**; Frontend `npm run build` + `npm test`: **9 / 9 passed**. |

---

## 2. Real-World Bugs Found & Fixed During Live Validation

1. **`docker-proxy` `IMAGES=0` vs `docker-py` `container.image` (`403 Forbidden`):**
   - `docker_monitor.py` originally accessed `container.image.tags`, which triggers `GET /images/{id}/json` (blocked by `IMAGES=0` on `docker-proxy`).
   - **Fix:** Updated `docker_monitor.py` to read `attrs.get("Config", {}).get("Image")` directly from the container payload without requiring `IMAGES=1` permission.
2. **Post-Restart Container Readiness Race:**
   - `recovery_engine.py` originally ran only a single immediate HTTP health check 0ms after `container.restart()`, causing `verification_status: unhealthy` while `uvicorn` was still binding port `8081`.
   - **Fix:** Added a bounded 3-attempt readiness retry (`1.5s` interval) after `restart_docker_container` / `restart_k8s_pod`.
3. **Trivy DB Cold-Download Timeout & Persistence:**
   - First Trivy run downloaded `trivy-db:2` (~149 MiB), exceeding the initial 60s subprocess timeout.
   - **Fix:** Added `trivy_cache:/root/.cache/trivy` volume in `docker-compose.yml`, switched `backend/Dockerfile` to `COPY --from=ghcr.io/aquasecurity/trivy:0.58.2`, added `.dockerignore` files, and increased Trivy timeout to `180s`.
