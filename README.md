# AegisOps AI

**Detect. Understand. Recover. Learn.**

AegisOps AI is an open-source DevOps operations center and Site Reliability Engineering (SRE) platform. It unifies infrastructure monitoring, log correlation, event-driven automation, evidence-grounded AI root cause analysis, vulnerability scanning, and policy-controlled recovery in a single web application and REST API.

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Core Capabilities](#core-capabilities)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
- [Testing and Verification](#testing-and-verification)
- [Repository Structure](#repository-structure)
- [Documentation](#documentation)
- [Security Principles](#security-principles)
- [Maintainer](#maintainer)
- [License](#license)

---

## Overview

Modern engineering teams spend significant time diagnosing failed services across containers, metrics, logs, and deployments. AegisOps AI provides a structured, auditable workflow from initial detection through verified recovery:

1. **Detect** — Continuous HTTP health checks, Prometheus metrics, Docker container inspection, Kubernetes pod/event monitoring, and configurable alert rules.
2. **Understand** — Automatic incident creation, Loki LogQL correlation, and structured AI root cause analysis powered by local Ollama models using verified database evidence.
3. **Recover** — Allowlisted recovery actions gated by role-based access control, non-self-approval checks, dry-run validation, concurrency locks, and an emergency kill switch.
4. **Learn** — Post-recovery health verification, MTTD/MTTR reliability reporting, execution timelines, and immutable audit logs.

---

## Architecture

```text
+---------------------------+       REST / JSON       +----------------------------------+
|  React + Vite + Tailwind  | <---------------------> |         FastAPI Backend          |
|  (Light / Dark / System)  |     JWT Bearer Auth     |  /api/v1 + Automation Scheduler  |
+---------------------------+                         +--------+--------+-------+--------+
                                                               |        |       |
          +--------------------+-------------------+-----------+        |       +-------------------+
          v                    v                   v                    v                           v
+------------------+  +------------------+  +--------------+  +--------------------+  +-----------------------+
|  PostgreSQL 16   |  | Prometheus +     |  |  Ollama LLM  |  | Restricted Docker  |  | Kubernetes Cluster    |
|  (Alembic 0009)  |  | Loki Logs        |  |  (Local RCA) |  | Socket Proxy       |  | & Trivy Scanner       |
+------------------+  +------------------+  +--------------+  +--------------------+  +-----------------------+
```

---

## Core Capabilities

- **Enterprise Operations Console**
  - Fixed navigation shell with Light, Dark, and System (OS-synced) themes persisted per user.
  - Interactive System Architecture view reporting live connectivity for the backend, PostgreSQL, Docker, Prometheus, Loki, Ollama, Kubernetes, CI/CD, and Trivy.
- **Automation Engine**
  - Event-driven rule pipeline (`app_health_failed`, `metric_threshold_breached`, `incident_created`, `deployment_failed`, `k8s_pod_failed`, `security_finding`) with 60-second event deduplication, per-rule cooldowns, dry-run testing, pause/resume, and global emergency stop.
  - Database-locked scheduled jobs for continuous application health checks, Kubernetes pod checks, stale incident detection, and operational summaries.
- **Infrastructure and Kubernetes**
  - Project and application management with ownership authorization.
  - Read-only Docker monitoring through a restricted `docker-socket-proxy` service.
  - Kubernetes pod and event monitoring, controlled pod restarts, bounded deployment scaling, and a built-in Kubernetes manifest generator (`Deployment`, `Service`, `Ingress`, `Namespace`).
- **AI Root Cause Analysis**
  - Structured JSON RCA via Ollama (`llama3.2:3b` by default) citing database evidence, confidence levels, and explicit uncertainty notes.
- **Controlled Self-Healing**
  - Allowlisted recovery actions, mandatory human approval for high-impact operations, non-self-approval enforcement, and independent post-recovery health verification.
- **CI/CD and DevSecOps**
  - GitHub Actions CI/CD workflow, HMAC-SHA256 verified deployment webhooks with replay protection, and Trivy container vulnerability scanning.
- **Authentication and Access Control**
  - JWT access and refresh token rotation, `bcrypt` password hashing, single-use hashed password reset tokens with rate limiting, in-app notifications, and five RBAC roles (`Administrator`, `Project Owner`, `DevOps Engineer`, `Developer`, `Viewer`).

---

## Quick Start

### Docker Compose

```bash
git clone https://github.com/jaimiltrived/AegisOps-AI.git
cd AegisOps-AI
cp .env.example .env
docker compose up --build -d
```

Service endpoints:

| Service | Address |
| :--- | :--- |
| Frontend UI | `http://localhost:5173` |
| Backend API & OpenAPI Docs | `http://localhost:8000/docs` |
| Demo Failure-Injection App | `http://localhost:8081/health` |
| Prometheus | `http://localhost:9090` |
| Loki | `http://localhost:3100` |

### Local Development

**Backend:**

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

**Frontend:**

```bash
cd frontend
npm ci
npm run dev
```

---

## Configuration

Copy `.env.example` to `.env` and configure settings for your environment:

- `DATABASE_URL` — PostgreSQL or SQLite connection string.
- `JWT_SECRET_KEY` — Signing key for access and refresh tokens.
- `PROMETHEUS_URL`, `LOKI_URL`, `DOCKER_HOST` — Monitoring endpoints.
- `OLLAMA_URL`, `OLLAMA_MODEL` — Local Ollama inference configuration.
- `KUBECONFIG_PATH`, `K8S_NAMESPACE` — Kubernetes cluster connection settings.
- `GITHUB_WEBHOOK_SECRET` — HMAC-SHA256 secret for GitHub deployment webhooks.
- `RECOVERY_EMERGENCY_DISABLE` — Global kill switch for recovery execution.
- `AUTOMATION_SCHEDULER_ENABLED`, `AUTOMATION_SCHEDULER_TICK_SECONDS` — Background automation scheduler controls.

---

## Testing and Verification

Run the automated test suites locally:

```bash
# Backend tests (35 tests)
cd backend
pytest -v

# Frontend production build and unit tests (12 tests)
cd frontend
npm run build
npm test
```

Database schema migrations are managed with Alembic (`0001_initial_auth_tables` through `0009_automation_engine`).

---

## Repository Structure

```text
AegisOps-AI/
├── backend/              # FastAPI control plane, SQLAlchemy models, Alembic migrations, pytest suite
├── frontend/             # React, TypeScript, Vite, Tailwind CSS UI and Vitest suite
├── demo-app/             # Sample application with controlled failure-injection endpoints
├── infrastructure/       # Kubernetes, Terraform, and Ansible reference configurations
├── monitoring/           # Prometheus and Loki configuration files
├── .github/              # GitHub Actions CI/CD workflow and issue/PR templates
├── docker-compose.yml    # Full local stack definition
└── *.md                  # Architecture, API, installation, security, and verification docs
```

---

## Documentation

| Document | Description |
| :--- | :--- |
| [INSTALLATION.md](INSTALLATION.md) | Docker Compose and local installation instructions |
| [ARCHITECTURE.md](ARCHITECTURE.md) | System architecture and component boundaries |
| [AUTOMATION_ARCHITECTURE.md](AUTOMATION_ARCHITECTURE.md) | Automation engine, scheduler, and safety controls |
| [API_DOCUMENTATION.md](API_DOCUMENTATION.md) | REST API reference and authentication details |
| [DEVELOPMENT.md](DEVELOPMENT.md) | Developer setup, migrations, and testing guide |
| [SECURITY.md](SECURITY.md) | Security model and vulnerability disclosure policy |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Contribution guidelines |
| [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) | Community code of conduct |
| [ROADMAP.md](ROADMAP.md) | Development milestones and roadmap |
| [CHANGELOG.md](CHANGELOG.md) | Version history |

---

## Security Principles

1. **No Unrestricted Shell or Docker Access:** The AI engine never executes commands. Infrastructure operations pass through allowlisted, RBAC-enforced services and a restricted Docker socket proxy.
2. **Human-in-the-Loop Recovery:** High-impact recovery actions require approval from an authorized user other than the requester (`403` on self-approval).
3. **Verified Webhooks and Tokens:** GitHub webhooks enforce `X-Hub-Signature-256` HMAC-SHA256 validation and delivery replay protection; password reset tokens are hashed, single-use, rate-limited, and time-bounded.

---

## Maintainer

- **Jaimil Trivedi** — Founder and Lead Maintainer
  - GitHub: [github.com/jaimiltrived](https://github.com/jaimiltrived)
  - LinkedIn: [linkedin.com/in/jaimil-trivedi-5bb065343](https://www.linkedin.com/in/jaimil-trivedi-5bb065343/)

---

## License

This project is licensed under the [MIT License](LICENSE).
