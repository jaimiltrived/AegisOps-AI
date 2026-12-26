# AegisOps AI

> **Detect. Understand. Recover. Learn.**

An open-source, AI-powered DevOps automation, infrastructure monitoring, incident investigation, and controlled self-healing platform.

## Overview

AegisOps AI brings infrastructure monitoring, log correlation, AI-assisted root cause analysis, CI/CD deployment verification, DevSecOps scanning, and policy-controlled recovery into one unified control plane.

## Key Features

- **Authentication & RBAC:** JWT access/refresh token rotation, `bcrypt` password hashing, audit logging, and 5 role tiers (`Administrator`, `Project Owner`, `DevOps Engineer`, `Developer`, `Viewer`).
- **Infrastructure & Application Monitoring:** Project & Application CRUD, scheduled/manual HTTP health checks, read-only Docker Engine monitoring, Prometheus metrics, and configurable threshold alerts.
- **Incident Management & Loki Logs:** Full incident lifecycle state machine, timeline events, investigation notes, and Loki LogQL correlation.
- **AI Root Cause Analysis (Ollama):** Evidence-grounded RCA generating structured hypotheses, confidence scores, cited evidence, and uncertainty notes without fabricating measurements.
- **Controlled Self-Healing Engine:** Allowlisted action catalog, non-self-approval RBAC gate, dry-run mode, atomic concurrency guard, emergency kill switch, and post-recovery health verification.
- **CI/CD & DevSecOps:** GitHub Actions workflow, HMAC-SHA256 verified deployment webhooks with replay protection, post-deploy health verification, and Trivy vulnerability scanning.
- **Resource, Cost & Reliability Intelligence:** CPU/RAM/storage trends, local cost estimation (labelled as estimates), MTTD/MTTR/Deployment & Recovery Effectiveness reports, plus Kubernetes, Terraform, and Ansible IaC examples.

## Architecture

```
+-----------------------+        REST / JSON        +------------------------+
|   React + Vite UI     | <-----------------------> |   FastAPI Backend      |
|   (TypeScript)        |    JWT Bearer Auth        |   (/api/v1)            |
+-----------------------+                           +-----------+------------+
                                                                |
        +-------------------+-------------------+---------------+---------------+
        v                   v                   v               v               v
+---------------+   +---------------+   +---------------+  +---------+  +--------------+
| PostgreSQL /  |   |  Prometheus   |   |     Loki      |  | Ollama  |  | Docker /     |
| SQLAlchemy    |   |  Metrics      |   |     Logs      |  | Local   |  | Trivy CLI    |
+---------------+   +---------------+   +---------------+  +---------+  +--------------+
```

## Documentation

- [Installation Guide](INSTALLATION.md)
- [Architecture](ARCHITECTURE.md)
- [API Documentation](API_DOCUMENTATION.md)
- [Development Guide](DEVELOPMENT.md)
- [Contributing](CONTRIBUTING.md)
- [Code of Conduct](CODE_OF_CONDUCT.md)
- [Security Policy](SECURITY.md)
- [Roadmap](ROADMAP.md) & [Changelog](CHANGELOG.md)

## Quick Start

```bash
git clone https://github.com/jaimiltrived/AegisOps-AI.git
cd AegisOps-AI
cp .env.example .env
docker compose up --build
```

- Frontend UI: `http://localhost:5173`
- Backend API & Swagger Docs: `http://localhost:8000/docs`
- Sample Failure-Injection Demo App: `http://localhost:8081/health`

## Maintainer

- **Jaimil Trivedi** — Founder and Lead Maintainer
  - GitHub: [@jaimiltrived](https://github.com/jaimiltrived)
  - LinkedIn: [Jaimil Trivedi](https://www.linkedin.com/in/jaimil-trivedi-5bb065343/)

## License

Licensed under the [MIT License](LICENSE).
