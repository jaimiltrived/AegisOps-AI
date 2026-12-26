# AegisOps AI `v0.9.5` — Live Runtime Verification Report

**Verification Date:** 2026-12-26  
**Host Environment:** Windows 11, Python 3.13.0, Node.js v26.13.1, Ollama (`http://127.0.0.1:11434` with `llama3.2:3b`, `qwen2.5-coder:7b`).  
**Not Installed on Host:** `docker`, `trivy`, `kubectl`, `kind`, `minikube`, `psql`.

---

## 1. Summary Matrix

| Integration / Area | Classification | Result | Remaining Limitation |
| :--- | :--- | :--- | :--- |
| **FastAPI Backend + Alembic (`0001`–`0008`) + SQLite** | **LIVE VERIFIED** | **PASS** | PostgreSQL 16 runtime requires Docker/psql. |
| **Demo App (`demo-app/app.py`) Failure Injection** | **LIVE VERIFIED** | **PASS** | Ran via `uvicorn` on `127.0.0.1:8081` (not container restart). |
| **Ollama AI RCA (`llama3.2:3b`)** | **LIVE VERIFIED** | **PASS** | Cold model load > 30s timed out gracefully (`status="unavailable"`); warmed model succeeded (`status="completed"`). |
| **Backend Automated Suite (`pytest -v`)** | **AUTOMATED TEST VERIFIED** | **32 / 32 PASS** | External Docker/Loki/Trivy/K8s mocked in unit tests. |
| **Frontend Build & Vitest (`npm run build && npm test`)** | **AUTOMATED TEST VERIFIED** | **9 / 9 PASS** | API client mocked in Vitest. |
| **Security Controls (RBAC, HMAC, Replay, Self-Approval, Kill Switch)** | **AUTOMATED TEST VERIFIED** | **PASS** | Password-reset rate limiter is in-memory per process (needs Redis for multi-instance). |
| **Docker Compose (`docker-proxy`, Postgres, Prometheus, Loki, Trivy)** | **NOT VERIFIED** | **N/A** | `docker` and `trivy` not installed on this host. |
| **Kubernetes (`kind` / `minikube`)** | **MOCKED** | **PASS (Mocked)** | `kubectl`/`kind`/`minikube` not installed on this host. |

---

## 2. Live E2E Verification Evidence (Real `demo-app` + Real `uvicorn` + Real `Ollama llama3.2:3b`)

**Command Executed:**
```powershell
.\backend\.venv\Scripts\python.exe "...\scratch\live_ollama_e2e.py"
```

**Actual Observed Output:**
```text
INFO  [alembic.runtime.migration] Running upgrade 0007_webhook_deliveries -> 0008_v090_features, Add notifications and password_reset_tokens tables
1. Initial health: healthy 200
2. Injected crash: {'status': 'crashed', 'reason': 'database_connection_pool_exhausted'}
3. Post-crash health: unhealthy 503
4. Auto-created incident: 4773cc32-17d8-425f-8257-6ac68cec018d Application Unavailable on sample-payment-api
5. Evidence attached count: 2
6. Live Ollama RCA status: completed
   Model: llama3.2:3b
   Summary: Application Unavailable on sample-payment-api in Production Environment
   Hypotheses: [
     {
       "cause": "Insufficient Connection to Loki Log Collection",
       "confidence": 0.9,
       "evidence_cited": ["Loki log collection unavailable"],
       ...
     },
     {
       "cause": "High HTTP Response Time",
       "confidence": 0.8,
       "evidence_cited": ["Recent metric snapshots show high HTTP response time (177.42ms)"],
       ...
     }
   ]
   Error: None
7. Recovery execution: succeeded verification: healthy
```

**Key Observation on Ollama Timeout:**
- On the first cold-start run with `OLLAMA_TIMEOUT_SECONDS=60.0`, `llama3.2:3b` exceeded the default timeout and `ai_analyzer.py` safely recorded `status: "unavailable"` (`Ollama unavailable: timed out`).
- After warming `llama3.2:3b` and setting `OLLAMA_TIMEOUT_SECONDS=120.0`, `POST /api/v1/ai/analyze-incident` returned `status: "completed"` with valid structured JSON citing actual `MetricSnapshot` latency (`177.42ms`) and Loki unavailability.

---

## 3. Automated Test & Build Evidence

- `cd "d:\AegisOps AI\backend"; .\.venv\Scripts\pytest.exe -v` → **32 passed, 1 warning in 16.44s** (`0` failures).
- `cd "d:\AegisOps AI\frontend"; npm run build; npm test` → **`tsc -b && vite build` succeeded**, **`9 passed` in `src/test/App.test.tsx`**.

---

## 4. Remaining Limitations Before `v1.0.0` Public Tag
1. **Docker Compose & Trivy:** Run `docker compose up --build` on a Docker-enabled host to live-verify `postgres`, `docker-proxy`, `prometheus`, `loki`, `trivy`, and `demo-app` container restart.
2. **Kubernetes Cluster:** Run `kind create cluster` and verify `/api/v1/k8s/pods`, `/api/v1/k8s/events`, and `restart_k8s_pod` against a live cluster.
3. **Multi-Instance Rate Limiting:** Password reset rate limiting is currently in-memory; back it with Redis before scaling `backend` to >1 replica.
