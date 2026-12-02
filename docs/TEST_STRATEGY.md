# Test Strategy — GENQUANTAA CSV Copilot

## 1. Test Pyramid & Methodology
The validation platform enforces automated testing across three tiers:
1. **Unit Tests**: Cryptographic functions (SHA-256), document parsing (PDF, DOCX, XLSX, TXT), security utilities (bcrypt, JWT claims), and LLM response sanitizers.
2. **API Integration Tests**: Testing FastAPI endpoints with in-memory asynchronous SQLite (`sqlite+aiosqlite`), validating authentication, authorization guards, project isolation, and electronic review workflows.
3. **End-to-End Build Verification**: TypeScript type checking (`tsc`) and production bundle compilation (`vite build`) to verify frontend syntax, import resolution, and responsive layout integrity.

---

## 2. Test Execution Environment
Tests do not require external cloud services, proprietary LLM API keys, or pre-existing databases:
- **Database**: SQLite in-memory engine dynamically configured for asynchronous pytest sessions.
- **AI Gateway**: `MockLLMProvider` deterministic responses returning structured validation requirements and quality flags.
- **Storage**: `LocalStorage` temporary mock directory in pytest temporary folders.

---

## 3. Running Test Suites

### Running Backend Tests
From the `backend/` directory:
```powershell
python -m pytest tests/ -v
```

### Running Specific Test Modules
```powershell
# Security and Token tests
python -m pytest tests/unit/test_security.py -v

# Document Parser tests
python -m pytest tests/unit/test_document_parser.py -v

# Mock LLM and AI Engine tests
python -m pytest tests/unit/test_llm.py -v

# API Authentication & RBAC tests
python -m pytest tests/api/test_auth.py -v

# Project Governance tests
python -m pytest tests/api/test_projects.py -v

# Requirements Workbench tests
python -m pytest tests/api/test_requirements.py -v
```

### Running Frontend Verification
From the `frontend/` directory:
```powershell
npm run build
```
This runs `tsc && vite build` ensuring 100% type safety and asset compilation.
