# Installation Guide

## Prerequisites

- **Docker & Docker Compose** (recommended for full stack: PostgreSQL, Prometheus, Loki, Backend, Frontend, Demo App)
- Or for local development without Docker: **Python 3.11+**, **Node.js 20+**, **Ollama** (optional, for local AI RCA)

## 1. Clone and Configure Environment

```bash
git clone https://github.com/jaimiltrived/AegisOps-AI.git
cd AegisOps-AI
cp .env.example .env
```

Edit `.env` and set strong values for:
- `JWT_SECRET_KEY` (32+ random characters)
- `POSTGRES_PASSWORD`
- `GITHUB_WEBHOOK_SECRET` (if receiving GitHub webhooks)

## 2. Run with Docker Compose

```bash
docker compose up --build
```

Services started:
- Frontend UI: `http://localhost:5173`
- Backend API: `http://localhost:8000` (`http://localhost:8000/docs`)
- Sample Demo App: `http://localhost:8081/health`
- Prometheus: `http://localhost:9090`
- Loki: `http://localhost:3100`
- PostgreSQL: `localhost:5432`

## 3. Local Development (SQLite Quickstart)

### Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```
