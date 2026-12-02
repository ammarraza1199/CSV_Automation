# GENQUANTAA CSV COPILOT — DEPLOYMENT & OPERATIONS GUIDE

**Document ID:** GQ-CSV-DEP-001  
**Version:** 1.0.0  
**Effective Date:** 2026-10-26  
**Status:** Approved Operations Baseline  

---

## 1. System Requirements & Prerequisites

- **Operating System:** Linux (Ubuntu 22.04 LTS / RHEL 9 recommended), macOS, or Windows 11 / Server 2022.
- **Python:** Version 3.11.x (CPython).
- **Node.js:** Version 20.x or 22.x LTS.
- **Database:** PostgreSQL 15.x or 16.x (production); SQLite supported for local development.
- **Message Broker:** Redis 7.x (for asynchronous Celery worker execution).

---

## 2. Environment Variables & Secret Configuration

Create a secure `.env` file in `backend/`:

```bash
# Environment Mode: 'development', 'staging', or 'production'
ENVIRONMENT=production

# Database Connection (PostgreSQL)
DATABASE_URL=postgresql://csv_admin:SECURE_STRONG_PASSWORD@localhost:5432/csv_copilot

# Cryptographic Secret Key (MUST be at least 32 characters in production)
# Failure to supply a 32+ character non-default key will cause startup abort (TASK-P0-05)
SECRET_KEY=9f8c3e2a1b7d5f4e6c8a0b2d4e6f8a0b1c3d5e7f9a1b3c5d7e9f1a3b5c7d9e1f

# Celery & Redis Configuration
REDIS_URL=redis://localhost:6379/0

# Storage Root Directory (Confined to prevent path traversal)
STORAGE_BASE_DIR=/var/data/csv_storage

# AI Provider Configuration
LLM_PROVIDER=mock  # Set to 'openai' for production with OPENAI_API_KEY
OPENAI_API_KEY=sk-prod-your-openai-api-key
```

---

## 3. Database Migration & Initialization Workflow

Before starting the web application or workers, apply Alembic migrations:
```bash
cd backend
# 1. Activate Python virtual environment
source venv/bin/activate  # or .\venv\Scripts\Activate.ps1 on Windows

# 2. Run schema upgrade to head
alembic upgrade head
```

---

## 4. Launching Application Services

### 4.1 Backend FastAPI Server
```bash
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### 4.2 Celery Asynchronous Background Worker
```bash
cd backend
celery -A app.worker.celery_app worker --loglevel=info --concurrency=4
```

### 4.3 Frontend SPA
```bash
cd frontend
# Build production bundle
npm run build

# Serve via NGINX or static asset server
# (For local preview: npm run preview)
```

---

## 5. Docker Compose Deployment (Single-Node Stack)

A production `docker-compose.yml` orchestrates all services:
```yaml
version: '3.8'

services:
  db:
    image: postgres:16-alpine
    restart: always
    environment:
      POSTGRES_DB: csv_copilot
      POSTGRES_USER: csv_admin
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - pgdata:/var/lib/postgresql/data
    networks:
      - csv_internal

  redis:
    image: redis:7-alpine
    restart: always
    networks:
      - csv_internal

  backend:
    build: ./backend
    restart: always
    command: sh -c "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"
    environment:
      - ENVIRONMENT=production
      - DATABASE_URL=postgresql://csv_admin:${DB_PASSWORD}@db:5432/csv_copilot
      - SECRET_KEY=${SECRET_KEY}
      - REDIS_URL=redis://redis:6379/0
      - STORAGE_BASE_DIR=/app/uploads
    depends_on:
      - db
      - redis
    networks:
      - csv_internal

  celery_worker:
    build: ./backend
    restart: always
    command: celery -A app.worker.celery_app worker --loglevel=info
    environment:
      - ENVIRONMENT=production
      - DATABASE_URL=postgresql://csv_admin:${DB_PASSWORD}@db:5432/csv_copilot
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - db
      - redis
    networks:
      - csv_internal

  frontend:
    build: ./frontend
    restart: always
    ports:
      - "80:80"
    depends_on:
      - backend
    networks:
      - csv_internal

networks:
  csv_internal:
    driver: bridge

volumes:
  pgdata:
```

---

## 6. Health Checks & Troubleshooting

- **API Health Check:** `GET /health` returns `{"status": "healthy", "database": "connected"}`.
- **Database Connection Failure:** If PostgreSQL is unreachable, application logs explicit error and exits immediately (fail-fast design).
- **Secret Key Error:** If `RuntimeError: Production secret key must be configured` appears in logs, ensure `SECRET_KEY` is at least 32 characters and does not match the default development secret.
