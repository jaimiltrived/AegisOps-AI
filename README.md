# AegisOps AI

> **Detect. Understand. Recover. Learn.**

An open-source, AI-powered DevOps automation, infrastructure monitoring, incident investigation, and self-healing platform.

## Overview

AegisOps AI helps developers, DevOps engineers, and SRE teams monitor applications, investigate infrastructure incidents, identify security vulnerabilities, and execute safe, human-approved recovery operations from a unified control plane.

## Project Status: Phase 1 (Foundation — `v0.1.0`)

Currently implemented in Phase 1:
- **Backend (`FastAPI`)**: Modular REST API (`/api/v1`), health check endpoint, JWT access + refresh token authentication, `bcrypt` password hashing, Role-Based Access Control (RBAC), and SQLAlchemy 2.0 + Alembic migrations.
- **Database (`PostgreSQL`)**: Relational schema for users, refresh tokens, and authentication audit logs.
- **Frontend (`React` + `TypeScript` + `Vite` + `Tailwind CSS`)**: Dark-themed DevOps console with Login, Registration, and Main Dashboard (with explicit Demo Mode distinction).
- **Containerization**: `Dockerfile`s for backend and frontend plus `docker-compose.yml` for local orchestration.

## Architecture

See [ARCHITECTURE.md](ARCHITECTURE.md) for the system architecture, security boundaries, and module roadmap.

## Quick Start

### 1. Environment Setup

```bash
cp .env.example .env
```

Update `JWT_SECRET_KEY` and database credentials in `.env` before running in shared environments.

### 2. Run with Docker Compose

```bash
docker compose up --build
```

- Frontend: `http://localhost:5173`
- Backend API: `http://localhost:8000`
- OpenAPI Docs: `http://localhost:8000/docs`

### 3. Local Development (Without Docker)

#### Backend

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

#### Frontend

```bash
cd frontend
npm install
npm run dev
```

## Running Tests

### Backend Tests

```bash
cd backend
pytest -v
```

### Frontend Tests

```bash
cd frontend
npm test
```

## Maintainer

- **Jaimil Trivedi** — Founder and Lead Maintainer
  - GitHub: [@jaimiltrived](https://github.com/jaimiltrived)
  - LinkedIn: [Jaimil Trivedi](https://www.linkedin.com/in/jaimil-trivedi-5bb065343/)

## License

Licensed under the [MIT License](LICENSE).
