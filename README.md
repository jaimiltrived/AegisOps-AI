# AegisOps AI

**Detect. Understand. Recover. Learn.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![CI/CD](https://github.com/jaimiltrived/AegisOps-AI/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/jaimiltrived/AegisOps-AI/actions/workflows/ci-cd.yml)
[![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=111827)](https://react.dev/)
[![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)

AegisOps AI is an open-source DevOps operations center and Site Reliability Engineering (SRE) platform. It unifies infrastructure monitoring, log correlation, event-driven automation, evidence-grounded AI analysis, vulnerability scanning, and policy-controlled recovery in a single web application and REST API.

If this project is useful to you, consider giving it a star. Contributions, bug reports, and feature ideas are welcome—see the [contribution guide](CONTRIBUTING.md).

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Technology Stack](#technology-stack)
- [Key Features](#key-features)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
- [Testing](#testing)
- [Documentation](#documentation)
- [Security](#security)
- [Maintainer](#maintainer)
- [License](#license)

## Overview

AegisOps AI provides an end-to-end operational workflow from incident detection through verified recovery:

```text
  Detect                  Understand               Recover                  Learn
  ------                  ----------               -------                  -----
  HTTP Health Checks      Auto Incident Creation   Allowlisted Actions      Health Verification
  Prometheus Metrics  ->  Loki LogQL Logs      ->  Non-Self RBAC Approval -> MTTD / MTTR Metrics
  Docker & Kubernetes     Ollama AI RCA            Dry-Run & Kill Switch    Audit & Postmortem
```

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

## Technology Stack

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, TanStack Query, React Router, Axios, Recharts, Lucide React
- **Backend:** Python 3.13, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic
- **Database:** PostgreSQL 16 (Docker Compose) and SQLite (local development and tests)
- **AI Engine:** Local Ollama (`llama3.2:3b` default)
- **Observability & Security:** Prometheus, Grafana Loki, Docker Socket Proxy, Kubernetes, Trivy (`0.58.2`), GitHub Actions

## Key Features

- **Authentication and RBAC:** JWT access/refresh token rotation, `bcrypt` password hashing, single-use hashed password reset tokens, audit logging, and 5 roles (`Administrator`, `Project Owner`, `DevOps Engineer`, `Developer`, `Viewer`).
- **Monitoring and Kubernetes:** Project/Application CRUD, HTTP health checks, read-only Docker monitoring, Prometheus metrics, Kubernetes pod/event monitoring, and a built-in Kubernetes manifest generator (`Deployment`, `Service`, `Ingress`, `Namespace`).
- **Incidents and Log Correlation:** Lifecycle state machine (`Detected` to `Closed`), automatic incident creation from Critical/High alerts, timeline events, and Loki LogQL queries.
- **AI SRE Intelligence (Ollama):** Root Cause Analysis, SRE Copilot Q&A, Postmortem Generator, Log Anomaly Summarizer, Security CVE Triage, Runbook Generator, Deployment Risk Analyzer, Capacity Advisor, Alert Tuning, and Reliability Briefing.
- **Automation Engine:** Event-driven rules with 60-second deduplication, cooldowns, dry-run testing, emergency stop, and DB-locked scheduled jobs.
- **Controlled Self-Healing:** Allowlisted recovery actions, mandatory non-self-approval, concurrency protection, global kill switch, and post-recovery health verification.
- **CI/CD and DevSecOps:** GitHub Actions workflow, HMAC-SHA256 webhook verification with replay protection, and Trivy vulnerability scanning.
- **Resource and Reliability Reports:** CPU/memory/storage trends, local cost estimates, MTTD, MTTR, and recovery effectiveness reports.
- **Classic Enterprise UI:** Fixed sidebar and top navbar with Light, Dark, and System theme modes plus an interactive System Architecture view.

## Quick Start

### Docker Compose

```bash
git clone https://github.com/jaimiltrived/AegisOps-AI.git
cd AegisOps-AI
cp .env.example .env
docker compose up --build -d
```

- **Frontend UI:** `http://localhost:5173`
- **Backend API Docs:** `http://localhost:8000/docs`
- **Demo App:** `http://localhost:8081/health`
- **Prometheus / Loki:** `http://localhost:9090` / `http://localhost:3100`

### Local Development

```bash
# Backend
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate | Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000

# Frontend
cd frontend
npm ci
npm run dev
```

## Configuration

Copy `.env.example` to `.env` and configure:
`DATABASE_URL`, `JWT_SECRET_KEY`, `CORS_ORIGINS`, `PROMETHEUS_URL`, `LOKI_URL`, `DOCKER_HOST`, `OLLAMA_URL`, `OLLAMA_MODEL`, `KUBECONFIG_PATH`, `K8S_NAMESPACE`, `GITHUB_WEBHOOK_SECRET`, `RECOVERY_EMERGENCY_DISABLE`, and `AUTOMATION_SCHEDULER_ENABLED`.

## Testing

```bash
# Backend (37 tests)
cd backend && pytest -v

# Frontend build and unit tests (12 tests)
cd frontend && npm run build && npm test
```

## Documentation

| Document | Purpose |
| :--- | :--- |
| [INSTALLATION.md](INSTALLATION.md) | Installation and Docker Compose setup |
| [ARCHITECTURE.md](ARCHITECTURE.md) | System architecture and boundaries |
| [AUTOMATION_ARCHITECTURE.md](AUTOMATION_ARCHITECTURE.md) | Automation engine and safety controls |
| [API_DOCUMENTATION.md](API_DOCUMENTATION.md) | REST API reference |
| [DEVELOPMENT.md](DEVELOPMENT.md) | Local development and migration guide |
| [SECURITY.md](SECURITY.md) | Security policy and reporting |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Contribution guidelines |
| [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) | Community code of conduct |
| [ROADMAP.md](ROADMAP.md) & [CHANGELOG.md](CHANGELOG.md) | Roadmap and release history |

Milestone releases (`v0.1.0` to `v1.0.0`) are available on [GitHub Releases](https://github.com/jaimiltrived/AegisOps-AI/releases).

## Security

- AI models never receive shell or Docker access; all actions pass through allowlisted, RBAC-enforced services and a restricted Docker socket proxy.
- High-impact recovery operations require approval from an authorized user other than the requester (`403` on self-approval).
- GitHub webhooks enforce `X-Hub-Signature-256` HMAC-SHA256 verification and replay protection.

## Maintainer

**Jaimil Trivedi** — Founder and Lead Maintainer  
GitHub: [github.com/jaimiltrived](https://github.com/jaimiltrived) | LinkedIn: [linkedin.com/in/jaimil-trivedi-5bb065343](https://www.linkedin.com/in/jaimil-trivedi-5bb065343/)

## License

Licensed under the [MIT License](LICENSE).
