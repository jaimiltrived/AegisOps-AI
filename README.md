# AegisOps AI

> **Detect. Understand. Recover. Learn.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Backend: FastAPI](https://img.shields.io/badge/Backend-FastAPI%20%7C%20Python%203.13-009688.svg)](backend/)
[![Frontend: React + TypeScript](https://img.shields.io/badge/Frontend-React%20%7C%20TypeScript%20%7C%20Vite-2563EB.svg)](frontend/)
[![Database: PostgreSQL 16](https://img.shields.io/badge/Database-PostgreSQL%2016%20%7C%20Alembic-336791.svg)](backend/alembic/)

An open-source, AI-powered **DevOps Operations Center** and **Site Reliability Engineering (SRE)** platform. AegisOps AI unifies infrastructure monitoring, log correlation, event-driven automation, evidence-grounded AI root cause analysis, DevSecOps scanning, and policy-controlled self-healing into a single control plane.

---

## Closed-Loop SRE Workflow

```text
  Monitor & Detect          Investigate & Diagnose         Approve & Recover            Verify & Learn
┌──────────────────┐      ┌──────────────────────┐      ┌────────────────────┐      ┌────────────────────┐
│ • HTTP Health    │      │ • Auto Incident      │      │ • Allowlisted Ops  │      │ • Independent      │
│ • Prometheus     │ ───► │ • Loki LogQL         │ ───► │ • Non-Self RBAC    │ ───► │   Health Check     │
│ • Docker / K8s   │      │ • Ollama AI RCA      │      │ • Dry-Run & Lock   │      │ • MTTD / MTTR      │
│ • Alert Rules    │      │ • Evidence Citations │      │ • Emergency Stop   │      │ • Audit & Postmortem│
└──────────────────┘      └──────────────────────┘      └────────────────────┘      └────────────────────┘
```

---

## Key Capabilities

- **Classic Enterprise Operations UI**
  - Light, Dark, and OS-synced System theme modes persisted per user.
  - Fixed sidebar and top navigation shell with environment filters, global search, and live system health status.
  - Interactive **System Architecture Topology** displaying live connection status for Backend, PostgreSQL, Docker, Prometheus, Loki, Ollama, Kubernetes, CI/CD, and Trivy.
- **Event-Driven & Scheduled Automation Engine**
  - Configurable automation rules with trigger events, cooldowns, deduplication (`dedupe_key`), dry-run testing, pause/resume, and global emergency stop.
  - DB-locked scheduled jobs for continuous application health checks, Kubernetes pod checks, stale incident detection, and operational summaries.
- **Infrastructure & Kubernetes Monitoring**
  - Project & Application management with ownership authorization and scheduled/manual HTTP health checks.
  - Read-only Docker monitoring via a **restricted Docker socket proxy** (`tecnativa/docker-socket-proxy`), Prometheus metrics with process fallback, and Loki LogQL correlation.
  - Kubernetes pod/event monitoring, controlled pod restarts, bounded deployment scaling, and a built-in **Project Kubernetes Manifest Generator** (`Deployment`, `Service`, `Ingress`, `Namespace`).
- **Evidence-Grounded AI Root Cause Analysis (Ollama)**
  - Structured JSON RCA (`llama3.2:3b` / configurable Ollama endpoint) citing actual database evidence, confidence levels, and explicit uncertainty notes — never inventing measurements or executing shell commands.
- **Policy-Controlled Self-Healing**
  - Allowlisted recovery actions, non-self-approval RBAC enforcement, atomic concurrency protection, dry-run mode, global kill switch (`RECOVERY_EMERGENCY_DISABLE`), and post-recovery health verification.
- **CI/CD & DevSecOps Security**
  - GitHub Actions CI/CD workflow, HMAC-SHA256 verified deployment webhooks with replay protection (`WebhookDelivery`), and Trivy container vulnerability scanning.
- **Authentication, RBAC & Notifications**
  - JWT access/refresh token rotation, `bcrypt` password hashing, single-use hashed password reset tokens with rate limiting, in-app notifications, and 5 RBAC roles (`Administrator`, `Project Owner`, `DevOps Engineer`, `Developer`, `Viewer`).

---

## System Architecture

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

## Quick Start

### Option 1: Docker Compose (Recommended)

```bash
git clone https://github.com/jaimiltrived/AegisOps-AI.git
cd AegisOps-AI
cp .env.example .env
docker compose up --build -d
```

Once healthy:
- **Frontend UI:** `http://localhost:5173`
- **Backend API & Swagger Docs:** `http://localhost:8000/docs`
- **Sample Failure-Injection Demo App:** `http://localhost:8081/health`
- **Prometheus:** `http://localhost:9090` | **Loki:** `http://localhost:3100`

### Option 2: Local Development (Without Docker)

**Backend:**
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Linux/macOS: source .venv/bin/activate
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

## Verification & Test Coverage

- **Backend (`pytest`):** 35 automated tests covering auth/RBAC, monitoring, incidents, AI RCA, controlled recovery, CI/CD & Trivy, analytics/reports, notifications, password reset, K8s manifest generation, and the automation engine.
- **Frontend (`vitest` & `tsc -b && vite build`):** 12 unit/integration tests and TypeScript production build.
- **Database Migrations:** Reproducible Alembic migration chain `0001` through `0009_automation_engine`.

---

## Documentation

| Document | Purpose |
| :--- | :--- |
| [INSTALLATION.md](INSTALLATION.md) | Step-by-step setup for Docker Compose and local environments |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Platform architecture and service boundaries |
| [AUTOMATION_ARCHITECTURE.md](AUTOMATION_ARCHITECTURE.md) | Event-driven automation engine, scheduler, and safety controls |
| [API_DOCUMENTATION.md](API_DOCUMENTATION.md) | REST API endpoints, auth, and schemas |
| [DEVELOPMENT.md](DEVELOPMENT.md) | Local development, migrations, and testing workflow |
| [SECURITY.md](SECURITY.md) | Security model, RBAC, and vulnerability reporting |
| [CONTRIBUTING.md](CONTRIBUTING.md) & [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) | Contributor guidelines and community standards |
| [ROADMAP.md](ROADMAP.md) & [CHANGELOG.md](CHANGELOG.md) | Release history and upcoming milestones |

---

## Security Design Principles

1. **Zero Unrestricted Shell/Docker Access:** The AI engine never executes commands; infrastructure operations pass through allowlisted, RBAC-gated services and a restricted Docker socket proxy.
2. **Human-in-the-Loop Recovery:** High-impact recovery actions require explicit approval from an authorized non-requester (`403` on self-approval).
3. **Webhook & Token Hardening:** GitHub webhooks enforce `X-Hub-Signature-256` HMAC-SHA256 verification and replay protection; password reset tokens are hashed, single-use, rate-limited, and expire automatically.

---

## Maintainer

- **Jaimil Trivedi** — Founder & Lead Maintainer
  - GitHub: [@jaimiltrived](https://github.com/jaimiltrived)
  - LinkedIn: [Jaimil Trivedi](https://www.linkedin.com/in/jaimil-trivedi-5bb065343/)

## License

Licensed under the [MIT License](LICENSE).
