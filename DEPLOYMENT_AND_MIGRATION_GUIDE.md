# GENQUANTAA CSV COPILOT — DEPLOYMENT AND MIGRATION GUIDE
## Production Deployment, Database Migration, and Operational Validation

**System**: GENQUANTAA CSV COPILOT  
**Document Version**: 2.0.0-GxP  
**Classification**: GxP Operations & Infrastructure Runbook  

---

## 1. Prerequisites and Environment Setup

### 1.1 Host Environment Requirements
- **Operating System**: Linux (Ubuntu 22.04 LTS / RHEL 9), macOS, or Windows 11 / Server 2022
- **Python**: 3.11.x (with `asyncio` and `uvicorn`)
- **Node.js**: 20.x LTS or 22.x LTS (with `npm` 10+)
- **Database (choose one)**:
  - **Option A (Relational)**: PostgreSQL 16+ or SQLite 3 (WAL mode enabled for local dev/testing)
  - **Option B (Document)**: MongoDB Atlas 7.0+ (Beanie ODM)
- **Object Storage**: Local filesystem (`uploads/`) or S3-compatible bucket (MinIO, AWS S3)
- **AI Service Provider**: Google Gemini API key or OpenAI API key (or `mock` provider for offline environments)

### 1.2 Environment Variables Configuration
Copy `.env.example` to `.env` and verify key configuration parameters:
```env
# Application
APP_ENV=production
APP_SECRET_KEY=<generate-32-byte-cryptographic-hex-string>
ALLOWED_ORIGINS=https://validation.genquantaa.com

# Database (Option A: PostgreSQL)
DATABASE_TYPE=sql
DATABASE_URL=postgresql+asyncpg://csvuser:securepass@localhost:5432/csvcopilot

# Database (Option B: MongoDB Atlas)
# DATABASE_TYPE=mongodb
# MONGODB_URL=mongodb+srv://<user>:<password>@cluster0.mongodb.net/csvcopilot?retryWrites=true&w=majority

# AI Provider
AI_PROVIDER=google
GOOGLE_API_KEY=<your-google-api-key>
AI_DEFAULT_MODEL=gemini-1.5-flash
AI_EXTRACTION_MODEL=gemini-1.5-flash
```

---

## 2. Database Migration & Regulatory Knowledge Base Seeding

### 2.1 Database Schema Migration
For PostgreSQL environments, apply schema migrations:
```bash
cd backend
alembic upgrade head
```

For SQLite local environments, tables are automatically synchronized on startup via `Base.metadata.create_all`.

### 2.2 Seeding Regulatory Knowledge Base
To seed the 8 core international standards (ICH Q9(R1), GAMP 5, 21 CFR Part 11, EU Annex 11, ALCOA+, NIST CSF 2.0, NIST AI RMF, EU AI Act) and their verified clauses:
```bash
cd backend
python -c "from app.db.session import engine; from app.services.regulatory_seed import seed_regulatory_knowledge_base_sync; from sqlalchemy.orm import sessionmaker; s = sessionmaker(bind=engine.sync_engine)(); seed_regulatory_knowledge_base_sync(s); s.close()"
```
*Note: In normal production operation, `main.py` automatically checks and seeds missing standards during lifespan startup.*

---

## 3. Building and Starting Services

### 3.1 Backend Service Startup
```bash
cd backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### 3.2 Frontend Production Build & Hosting
```bash
cd frontend
npm install
npm run build
```
Deploy the emitted `frontend/dist/` directory to Nginx, Caddy, or an S3/CloudFront static hosting distribution with a reverse proxy routing `/api/v1/` to the FastAPI backend on port 8000.

### 3.3 Sample Nginx Reverse Proxy Configuration
```nginx
server {
    listen 443 ssl http2;
    server_name validation.genquantaa.com;

    ssl_certificate /etc/ssl/certs/genquantaa.crt;
    ssl_certificate_key /etc/ssl/private/genquantaa.key;
    ssl_protocols TLSv1.2 TLSv1.3;

    # Frontend Static Assets
    location / {
        root /var/www/csvcopilot/frontend/dist;
        try_files $uri $uri/ /index.html;
    }

    # Backend API Endpoints
    location /api/v1/ {
        proxy_pass http://127.0.0.1:8000/api/v1/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

---

## 4. Verification and Health Check Checklist

- [x] Access `GET /api/v1/health` and verify HTTP 200 `{"status": "healthy"}`.
- [x] Access `GET /api/v1/regulatory/standards` and confirm all 8 standards return with active clause counts.
- [x] Navigate to **Document Intelligence** in the frontend, upload a sample document, and verify 35+ document type classification and confidence score.
- [x] Run a compliance assessment and verify that the completeness score is calculated deterministically with exact page citations.
- [x] Navigate to **Risk Intelligence**, author a test item across any of the 8 methodologies, and verify that it normalizes into the consolidated risk register.
- [x] Test the **AI Methodology Advisor** and verify explainable recommendations conforming to ICH Q9(R1).

