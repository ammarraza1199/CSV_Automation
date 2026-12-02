# GENQUANTAA CSV Copilot

> **AI-Powered Computerized System Validation (CSV) Automation Platform**  
> Designed for pharmaceutical, biotechnology, and medical device organizations under GxP regulatory governance (21 CFR Part 11, EU Annex 11, GAMP 5).

---

## 1. Quick Start with Docker

The fastest way to launch the entire platform (PostgreSQL, Redis, MinIO, Backend API, Celery Worker, and Frontend UI) is using Docker Compose:

```powershell
# 1. Clone or navigate to the repository
cd c:\Users\DELL\Downloads\ZeroKost\CSV_automation

# 2. Copy the example environment variables
cp .env.example .env

# 3. Build and launch all services
docker compose up --build -d
```

### Access URLs:
- **Frontend Application**: [http://localhost:3000](http://localhost:3000)
- **Backend Swagger / OpenAPI Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **MinIO Storage Console**: [http://localhost:9001](http://localhost:9001) (`minioadmin` / `minioadmin`)

---

## 2. Fast-Track Demo Credentials

The platform is pre-configured with the following user roles for demonstration and testing:

| Role | Email | Password | Permissions & Regulatory Scope |
| :--- | :--- | :--- | :--- |
| **Administrator** | `admin@test.com` | `TestPass123!` | System configuration, user provisioning, project oversight |
| **CSV Engineer** | `engineer@test.com` | `TestPass123!` | Document upload, AI extraction, requirement editing, review decisions |
| **Auditor** | `auditor@test.com` | `TestPass123!` | **Strictly Read-Only**: Can inspect requirements, RTM, and electronic audit trails (write operations rejected under 21 CFR Part 11) |

*(Quick demo buttons are also integrated on the Login screen for instant one-click testing).*

---

## 3. Running Test Suites

All tests run in-memory using asynchronous SQLite (`aiosqlite`) and the built-in deterministic `MockLLMProvider`, requiring no external cloud services, API keys, or Docker containers.

```powershell
# Navigate to the backend directory
cd c:\Users\DELL\Downloads\ZeroKost\CSV_automation\backend

# Run the complete test suite (40 tests with coverage report)
python -m pytest tests/ -v
```

### Running Specific Test Modules:
```powershell
# Authentication & Role-Based Access Control (RBAC) tests
python -m pytest tests/api/test_auth.py -v

# Project Governance & Multi-Tenancy tests
python -m pytest tests/api/test_projects.py -v

# Requirements Engineering & Review Workflow tests
python -m pytest tests/api/test_requirements.py -v

# Document Parsers (PDF, DOCX, XLSX, TXT) and SHA-256 Checksum tests
python -m pytest tests/unit/test_document_parser.py -v

# Mock LLM & Agent Run Provenance tests
python -m pytest tests/unit/test_llm.py -v

# Cryptographic Token & Password Hashing tests
python -m pytest tests/unit/test_security.py -v
```

---

## 4. Running Locally in Development Mode (Without Docker)

### Prerequisites:
- Python 3.11+
- Node.js 20+ and npm
- PostgreSQL 16 & Redis 7 (or run them via `docker compose up -d postgres redis minio`)

### Step 1: Start Backend API
```powershell
cd c:\Users\DELL\Downloads\ZeroKost\CSV_automation\backend

# Install Python dependencies
pip install -r requirements.txt

# Start the FastAPI server with hot-reload
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Step 2: Start Asynchronous Celery Worker (Optional for background processing)
```powershell
cd c:\Users\DELL\Downloads\ZeroKost\CSV_automation\backend
celery -A app.worker.celery_app worker --loglevel=info -P solo
```

### Step 3: Start Frontend SPA
```powershell
cd c:\Users\DELL\Downloads\ZeroKost\CSV_automation\frontend

# Install dependencies (if not already installed)
npm install

# Start Vite development server
npm run dev
```
Open [http://localhost:5173](http://localhost:5173) in your browser.

### Verifying Frontend Production Build:
```powershell
cd c:\Users\DELL\Downloads\ZeroKost\CSV_automation\frontend
npm run build
```

---

## 5. Technology Stack Architecture

- **Backend**: Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2.0 (Async), Alembic, SlowAPI.
- **Async Workers**: Celery 5.4, Redis 7, PyMuPDF, python-docx, openpyxl.
- **Frontend SPA**: React 19, TypeScript, Vite, Tailwind CSS, Lucide Icons, Axios.
- **AI Engine**: Deterministic `MockLLMProvider` (local testing) & `OpenAIProvider` with full `AgentRun` prompt/token provenance.
- **Storage Layer**: LocalStorage & S3/MinIO pluggable abstraction.

---

## 6. Architecture & Documentation Links

Detailed design and compliance documentation is available in the [`docs/`](./docs/) directory:
- [ARCHITECTURE.md](./docs/ARCHITECTURE.md) — System architecture, data flow, and database schema.
- [IMPLEMENTATION_PLAN.md](./docs/IMPLEMENTATION_PLAN.md) — Phased validation rollout roadmap.
- [IMPLEMENTATION_STATUS.md](./docs/IMPLEMENTATION_STATUS.md) — Feature status matrix and test results.
- [ASSUMPTIONS_AND_DECISIONS.md](./docs/ASSUMPTIONS_AND_DECISIONS.md) — Architecture decisions & regulatory rationale.
- [THREAT_MODEL.md](./docs/THREAT_MODEL.md) — STRIDE security analysis and mitigations.
- [TEST_STRATEGY.md](./docs/TEST_STRATEGY.md) — Multi-tier test pyramid and verification procedures.
