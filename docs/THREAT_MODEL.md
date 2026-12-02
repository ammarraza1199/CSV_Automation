# Threat Model — GENQUANTAA CSV Copilot

## 1. Asset Inventory & Trust Boundaries

```
[Untrusted Client / Web Browser]
       │  (HTTPS / JWT Bearer)
┌──────▼─────────────────────────────────────────────────┐
│ Trust Boundary: API Gateway / FastAPI v1               │
│ - Rate Limiting (SlowAPI)                              │
│ - JWT Validation & Claims Verification                 │
│ - RBAC Access Control (Role checks)                    │
└──────┬────────────────────────┬────────────────────────┘
       │                        │
┌──────▼────────────────┐┌──────▼────────────────────────┐
│ PostgreSQL 16 DB      ││ Celery Task Worker & Redis    │
│ - Encrypted at rest   ││ - Document Parsing            │
│ - Append-only audits  ││ - AI Gateway with LLM sandbox │
└───────────────────────┘└───────────────────────────────┘
```

### Critical Assets:
1. **Regulated Validation Deliverables**: URS, Risk Matrices, RTM, Validation Summary Reports.
2. **Audit Trails & Change Logs**: Append-only logs under 21 CFR Part 11.
3. **Proprietary Source Documents**: URS, FRS, SOPs uploaded by pharmaceutical sponsors.
4. **User Credentials & Access Tokens**: JWT secrets, hashed passwords.

---

## 2. Threat Analysis (STRIDE Model)

| Threat Category | Potential Vector | Mitigation Implemented |
| :--- | :--- | :--- |
| **Spoofing** | Attacker forging JWT access tokens to impersonate CSV engineers or administrators. | Cryptographically signed HS256/RS256 JWT tokens with short expiry (60m) and signature verification. |
| **Tampering** | Modifying requirements or audit logs to bypass validation reviews. | SHA-256 document hashing, versioned immutable requirement snapshots (`RequirementVersion`), and absence of update/delete endpoints on `audit_events`. |
| **Repudiation** | User denies approving a flawed requirement or modifying a risk score. | Strict electronic signature capture with mandatory user ID, timestamp, and review rationale recorded in audit trail. |
| **Information Disclosure** | Unauthorized users reading confidential validation artifacts from other projects. | Project membership checks (`require_project_membership`) enforced on all project-scoped API endpoints. |
| **Denial of Service** | Flooding document upload or AI extraction endpoints with oversized payloads. | File size limits (50MB maximum), SlowAPI rate limiting per IP, and asynchronous Celery job execution. |
| **Elevation of Privilege** | Auditor role attempting to modify or accept requirements. | Route-level dependency injection (`require_roles`) rejecting auditor write attempts with HTTP 403 Forbidden. |

---

## 3. Security Hardening Measures
- **Never Hardcode Secrets**: All secrets (`APP_SECRET_KEY`, database passwords) are injected exclusively through environment variables.
- **Secure File Storage**: File uploads are validated for MIME type and file extension before parsing. File paths are randomized via UUIDs to prevent directory traversal attacks.
- **AI Output Sanitization**: AI extraction outputs must pass Pydantic schema validation before being converted into database records. Malformed LLM outputs are flagged and halted.
