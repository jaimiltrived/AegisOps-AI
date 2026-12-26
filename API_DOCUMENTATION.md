# API Documentation

AegisOps AI exposes a versioned REST API under `/api/v1/`. Interactive OpenAPI (Swagger) documentation is available at `/docs` and ReDoc at `/redoc` when the backend is running.

## Authentication (`/api/v1/auth`)
- `POST /auth/register` — Register a new user account.
- `POST /auth/login` — Authenticate and receive JWT access + refresh tokens.
- `POST /auth/refresh` — Rotate refresh token and issue a new token pair.
- `POST /auth/logout` — Revoke refresh token.
- `GET /auth/me` — Get current authenticated user profile.

## Projects & Applications (`/api/v1/projects`, `/api/v1/applications`)
- `GET /projects`, `POST /projects`, `GET /projects/{id}`, `PUT /projects/{id}`, `DELETE /projects/{id}`
- `GET /applications`, `POST /applications`, `GET /applications/{id}`, `PUT /applications/{id}`, `DELETE /applications/{id}`
- `POST /applications/{id}/check` — Trigger an immediate HTTP health check.

## Monitoring & Alerting (`/api/v1/monitoring`)
- `GET /monitoring/overview` — Live project/app counts, Docker & Prometheus status, active alerts.
- `GET /monitoring/containers` — Read-only Docker Engine container list and stats.
- `GET /monitoring/prometheus` — Prometheus CPU, memory, and target availability.
- `GET /monitoring/metrics` — Historical `MetricSnapshot` records.
- `GET /monitoring/rules`, `POST /monitoring/rules` — Configurable alert threshold rules.
- `GET /monitoring/alerts` — Triggered alert history.

## Incidents & Loki Logs (`/api/v1/incidents`)
- `GET /incidents`, `POST /incidents`, `GET /incidents/{id}`, `GET /incidents/{id}/timeline`
- `PATCH /incidents/{id}/status` — State-machine-validated status transition.
- `POST /incidents/{id}/notes` — Append investigation note.
- `POST /incidents/{id}/investigate` — Correlate recent metrics and Loki logs.
- `GET /incidents/logs/query` — Direct LogQL query endpoint.

## AI Root Cause Analysis (`/api/v1/ai`)
- `POST /ai/analyze-incident` — Run evidence-grounded Ollama RCA.
- `GET /ai/analyses/{id}`, `GET /ai/incidents/{id}/analyses`

## Self-Healing Recovery (`/api/v1/recovery`)
- `GET /recovery/actions` — Allowlisted action catalog and emergency kill-switch state.
- `POST /recovery/emergency-stop` — Toggle global kill switch (`Administrator` / `DevOps Engineer`).
- `GET /recovery/requests`, `POST /recovery/requests` — Submit recovery request (supports `dry_run`).
- `POST /recovery/requests/{id}/approve`, `POST /recovery/requests/{id}/reject` — Non-self-approval RBAC gate.
- `POST /recovery/requests/{id}/execute` — Atomic policy-controlled execution + post-recovery verification.
- `GET /recovery/executions` — Execution audit history.

## CI/CD & DevSecOps (`/api/v1/deployments`, `/api/v1/security`)
- `GET /deployments`, `POST /deployments`, `GET /deployments/{id}`
- `POST /deployments/webhooks/github` — HMAC-SHA256 (`X-Hub-Signature-256`) verified webhook with replay protection.
- `POST /security/scans`, `GET /security/scans`, `GET /security/vulnerabilities`

## Resource, Cost & Reliability Intelligence (`/api/v1/analytics`, `/api/v1/reports`)
- `GET /analytics/resources` — CPU/memory/storage utilization trends and idle/sizing recommendations.
- `GET /analytics/costs` — Configurable local monthly cost estimates (labelled as estimates).
- `GET /reports/overview`, `GET /reports/reliability` — MTTD, MTTR, Deployment Success Rate, Recovery Effectiveness.
