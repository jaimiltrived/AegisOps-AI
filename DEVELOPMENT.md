# Development Guide

## Repository Layout

- `backend/`: FastAPI application, SQLAlchemy models, Alembic migrations (`0001`–`0007`), and `pytest` suite.
- `frontend/`: React + TypeScript + Vite + Tailwind CSS UI and `vitest` suite.
- `demo-app/`: Sample FastAPI service with controlled failure-injection endpoints.
- `monitoring/`: Prometheus and Loki configuration files.
- `infrastructure/`: Kubernetes manifests, Terraform examples, and Ansible playbooks.

## Running Tests

### Backend (`pytest`)
```bash
cd backend
pytest -v
```

### Frontend (`vitest` + TypeScript build)
```bash
cd frontend
npm run build
npm test
```

## Database Migrations

Create a new migration after modifying SQLAlchemy models:
```bash
cd backend
alembic revision --autogenerate -m "describe_change"
alembic upgrade head
```
