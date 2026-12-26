# AegisOps AI — Feature Implementation Matrix (`v0.9.0`)

Classification legend:
- **IMPLEMENTED AND LIVE VERIFIED**: Verified running against real local runtime without mocks.
- **IMPLEMENTED AND TEST VERIFIED**: Implemented and verified via automated tests (`pytest` / `vitest`).
- **IMPLEMENTED BUT MOCKED**: Implemented in code, but external dependency (Docker, Trivy, Loki, Ollama, Prometheus) was mocked in tests.
- **PARTIALLY IMPLEMENTED**: Core exists, but some master-spec sub-features are missing.
- **NOT IMPLEMENTED**: Not yet built.

---

## Backend & Platform Capabilities

| Master Spec Module | Feature | Classification | Notes / File Reference |
| :--- | :--- | :--- | :--- |
| **Auth (Module A)** | Register, Login, JWT, Refresh Rotation, Logout, `GET /me`, RBAC | **IMPLEMENTED AND TEST VERIFIED** | `auth.py`, `deps.py`, `security.py` (6/6 tests pass). |
| **Auth (Module A)** | Password Reset (`/password-reset/request`, `/confirm`) | **IMPLEMENTED AND TEST VERIFIED** | `auth.py`, `password_reset_tokens` (single-use, rate-limited, no enumeration). |
| **Projects & Apps (Module B)** | Project CRUD, Application CRUD, Ownership Auth | **IMPLEMENTED AND TEST VERIFIED** | `projects.py`, `applications.py`. |
| **Monitoring (Module C)** | HTTP Health Checks & `MetricSnapshot` persistence | **IMPLEMENTED AND TEST VERIFIED** | `health_checker.py` (verified against `demo-app` ASGI & `httpx` mocks). |
| **Monitoring (Module C)** | Docker Engine Container Monitoring | **IMPLEMENTED BUT MOCKED** | `docker_monitor.py` (Docker not installed on host). |
| **Monitoring (Module C)** | Prometheus Metrics & Alert Rules | **IMPLEMENTED BUT MOCKED** | `prometheus_client.py`, `alert_engine.py`. |
| **Incidents (Module D)** | Incident Lifecycle, State Machine, Timeline, Notes, Auto-Creation | **IMPLEMENTED AND TEST VERIFIED** | `incidents.py`, `alert_engine.py`. |
| **Incidents (Module D)** | Loki Log Correlation (`LogQL`) | **IMPLEMENTED BUT MOCKED** | `loki_client.py` (Loki not running on host). |
| **AI RCA (Module E)** | Ollama Evidence-Grounded Root Cause Analysis | **IMPLEMENTED BUT MOCKED** | `ai_analyzer.py`, `ai.py` (`ollama.exe` installed, inference mocked in tests). |
| **Self-Healing (Module F)** | Allowlisted Catalog, Non-Self-Approval, Dry-Run, Kill Switch, Concurrency Guard | **IMPLEMENTED AND TEST VERIFIED** | `recovery.py`, `recovery_engine.py`, `recovery_approvals`. |
| **Self-Healing (Module F)** | Live Docker Container Restart | **IMPLEMENTED BUT MOCKED** | Tested with mocked Docker client + real `demo-app`. |
| **CI/CD (Module G)** | Deployments, Post-Deploy Health Check, Failure Incident, GitHub HMAC Webhook | **IMPLEMENTED AND TEST VERIFIED** | `deployments.py`, `ci-cd.yml`, `webhook_deliveries`. |
| **DevSecOps (Module H)** | Trivy Vulnerability Scanning & CVE Persistence | **IMPLEMENTED BUT MOCKED** | `trivy_scanner.py`, `security.py` (Trivy CLI not installed on host). |
| **Cost & Resource (Module I)** | Resource Trends, Idle Detection, Local Cost Estimates | **IMPLEMENTED AND TEST VERIFIED** | `analytics.py`, `analytics_engine.py`. |
| **Notifications (Module J)** | In-App Notifications, Read/Unread, Auto-Triggers | **IMPLEMENTED AND TEST VERIFIED** | `notifications.py`, `NotificationsPanel.tsx`, migration `0008`. |
| **Reporting (Module K)** | MTTD, MTTR, Deployment & Recovery Effectiveness | **IMPLEMENTED AND TEST VERIFIED** | `reports.py`, `analytics_engine.py`. |
| **Kubernetes (Phase 7 & 9)** | K8s Manifests, Pod/Event Monitoring & Bounded Recovery | **IMPLEMENTED BUT MOCKED** | `k8s_monitor.py`, `kubernetes.py`, `KubernetesPanel.tsx`; mocked in tests (no live cluster on host). |
| **Demo App** | Sample Failure-Injection Service (`/simulate/crash`, `/simulate/recover`) | **IMPLEMENTED AND TEST VERIFIED** | `demo-app/app.py`, `test_e2e_recovery_workflow.py`. |

---

## Frontend Pages & Components

| Component / Panel | Classification | Notes |
| :--- | :--- | :--- |
| `LoginPage.tsx`, `RegisterPage.tsx` | **IMPLEMENTED AND TEST VERIFIED** | Real JWT auth & error handling. |
| `OverviewPanel.tsx`, `ProjectsPanel.tsx`, `ContainersPanel.tsx`, `AlertsPanel.tsx` | **IMPLEMENTED AND TEST VERIFIED** | Wired to `/api/v1/*`; distinguishes `Unavailable` from `0`. |
| `IncidentsPanel.tsx` | **IMPLEMENTED AND TEST VERIFIED** | Includes timeline, notes, Loki correlation, and AI RCA trigger. |
| `RecoveryPanel.tsx` | **IMPLEMENTED AND TEST VERIFIED** | Includes dry-run, Approve/Reject/Execute, and emergency kill switch. |
| `DeploymentsPanel.tsx`, `SecurityPanel.tsx` | **IMPLEMENTED AND TEST VERIFIED** | Wired to `/api/v1/deployments` and `/api/v1/security`. |
| `ResourceIntelligencePanel.tsx`, `AnalyticsPanel.tsx`, `ReliabilityPanel.tsx` | **IMPLEMENTED AND TEST VERIFIED** | Wired to `/api/v1/analytics/*` and `/api/v1/reports/*`. |
| Dedicated Landing / Notifications / Team Mgmt / Settings Pages | **NOT IMPLEMENTED** | Control plane uses `DashboardPage.tsx` tabs (`account` & `roadmap` cover profile/API docs). |
