# Changelog

All notable changes to **AegisOps AI** are documented in this file.

## [0.9.0] - 2026-12-26
### Added
- **Docker Integration:** Restricted `tecnativa/docker-socket-proxy:0.3.0` (`CONTAINERS`, `INFO`, `PING`, `POST` only), pinned Trivy `v0.58.2` in `backend/Dockerfile`, and `host.docker.internal` Ollama connectivity in `docker-compose.yml`.
- **Notifications Module:** `notifications` table (migration `0008_v090_features`), `/api/v1/notifications` APIs, automatic incident/recovery/security notifications, and `NotificationsPanel.tsx`.
- **Password Reset:** `password_reset_tokens` table, SHA-256 hashed single-use tokens, 15-minute expiry, per-email/IP rate limiting, zero account enumeration, refresh token revocation, and audit logging.
- **Kubernetes Runtime:** `kubernetes==31.0.0` read-only pod/event monitoring (`/api/v1/k8s/pods`, `/api/v1/k8s/events`), `KubernetesPanel.tsx`, and allowlisted `restart_k8s_pod` / bounded `scale_k8s_deployment` recovery actions.

## [0.8.0-rc] - 2026-12-26
### Added
- Open-source documentation suite (`CODE_OF_CONDUCT.md`, `SECURITY.md`, `CHANGELOG.md`, `ROADMAP.md`, `API_DOCUMENTATION.md`, `INSTALLATION.md`, `DEVELOPMENT.md`).
- GitHub issue templates (bug, feature, security) and pull request template.
- Sample failure-injection `demo-app` and end-to-end recovery demonstration test.

## [0.7.0] - 2026-12-26
### Added
- Kubernetes (`infrastructure/k8s/`), Terraform (`infrastructure/terraform/`), and Ansible (`infrastructure/ansible/`) IaC examples.
- Resource Intelligence (`/api/v1/analytics/resources`) and local Cost Estimation (`/api/v1/analytics/costs`).
- Reliability Intelligence (`/api/v1/reports/overview`, `/api/v1/reports/reliability`) with MTTD, MTTR, Deployment Success Rate, and Recovery Effectiveness.
- GitHub webhook HMAC-SHA256 (`X-Hub-Signature-256`) and replay protection (`webhook_deliveries` table, migration `0007_webhook_deliveries`).

## [0.6.0] - 2026-12-15
### Added
- CI/CD deployment tracking (`/api/v1/deployments`) and post-deployment health verification.
- Trivy vulnerability scanning (`/api/v1/security/scans`, `/api/v1/security/vulnerabilities`).
- GitHub Actions CI/CD workflow (`.github/workflows/ci-cd.yml`).
- Phase 5 safety audit fixes (`recovery_approvals`, self-approval prevention, project container allowlist, atomic concurrency guard).

## [0.5.0] - 2026-12-15
### Added
- Policy-controlled Self-Healing Engine (`/api/v1/recovery`), dry-run mode, emergency kill switch, and post-recovery health verification.

## [0.4.0] - 2026-12-15
### Added
- Evidence-grounded AI Root Cause Analysis via Ollama (`/api/v1/ai/analyze-incident`).

## [0.3.0] - 2026-12-15
### Added
- Incident Management lifecycle, timeline events, and Loki log correlation (`/api/v1/incidents`).

## [0.2.0] - 2026-12-15
### Added
- Project & Application CRUD, Docker Engine monitoring, Prometheus integration, HTTP health checks, and configurable Alerting.

## [0.1.0] - 2026-12-11
### Added
- FastAPI + React + TypeScript + PostgreSQL/SQLAlchemy + Alembic foundation with JWT auth and RBAC.
