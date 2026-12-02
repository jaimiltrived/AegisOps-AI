# AegisOps AI — Architecture

## System Overview

AegisOps AI follows a modular, API-first architecture designed around strict security boundaries:

```
+-----------------------+        REST / JSON        +------------------------+
|   React + Vite UI     | <-----------------------> |   FastAPI Backend      |
|   (TypeScript)        |    JWT Bearer Auth        |   (/api/v1)            |
+-----------------------+                           +-----------+------------+
                                                                |
                                                                v
                                                    +------------------------+
                                                    |  PostgreSQL Database   |
                                                    |  (SQLAlchemy + Alembic)|
                                                    +------------------------+
```

## Phase 1 Modules

### 1. Backend (`backend/app/`)
- `core/config.py`: Environment-driven configuration using `pydantic-settings`.
- `core/security.py`: `bcrypt` password hashing, JWT access/refresh token creation and verification.
- `core/database.py`: SQLAlchemy engine, session management, and declarative base.
- `models/`: Relational models (`User`, `RefreshToken`, `AuditLog`) with UTC timestamps.
- `schemas/`: Pydantic v2 request/response contracts.
- `api/deps.py`: FastAPI dependencies for current user resolution and RBAC enforcement.
- `api/v1/`: Versioned API routers (`health.py`, `auth.py`, `dashboard.py`).

### 2. Frontend (`frontend/src/`)
- `api/`: Axios client with automatic JWT attachment and token refresh interceptor.
- `context/AuthContext.tsx`: Authentication state management.
- `components/`: Reusable UI primitives (`Sidebar`, `Navbar`, `StatCard`, `StatusBadge`, `DemoChartCard`).
- `pages/`: `LoginPage`, `RegisterPage`, `DashboardPage`.

## Security Boundaries
1. **No Secrets in Source Code**: All secrets (`JWT_SECRET_KEY`, `DATABASE_URL`) are loaded from environment variables.
2. **Backend-Enforced RBAC**: Roles (`Administrator`, `Project Owner`, `DevOps Engineer`, `Developer`, `Viewer`) are verified on the backend.
3. **Token Lifecycle**: Short-lived access tokens paired with revocable refresh tokens stored in PostgreSQL.
4. **No Unrestricted Shell Access**: Future AI and self-healing modules will route through an allowlisted execution engine.
