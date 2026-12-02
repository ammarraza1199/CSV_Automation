# Architecture Assumptions & Engineering Decisions

## 1. Compliance & Regulatory Constraints
- **21 CFR Part 11 / EU Annex 11**: All automated assistance is treated as draft generation. AI never auto-approves any artifact. Every requirement acceptance, rejection, or edit must be attributed to an authorized human actor with recorded electronic rationale.
- **Auditor Role Isolation**: Users with the `auditor` role possess strictly read-only capabilities. Any attempt by an auditor to perform state mutations (create requirement, accept/reject, update project) is rejected at the API layer with HTTP 403 Forbidden.
- **Append-Only Auditing**: Audit events and change records are stored in dedicated tables without update or delete endpoints.

## 2. Technical Decisions
- **SQLAlchemy 2.0 Async Engine**: The backend relies on SQLAlchemy's asynchronous dialect `asyncpg` for PostgreSQL production deployments and `sqlite+aiosqlite` for in-memory automated testing. Connection pooling parameters (`pool_size`, `max_overflow`) are dynamically omitted when running SQLite in-memory to prevent dialect mismatch exceptions.
- **Bcrypt Password Security**: Direct `bcrypt` library integration is utilized rather than legacy `passlib` crypt contexts to ensure compatibility with modern bcrypt releases (>= 4.0.0) without version inspection deprecation errors.
- **Document Anchoring & Deduplication**: Every uploaded source document is fingerprinted via SHA-256 upon reception. Text paragraphs and headings are recorded as `SourceAnchor` records, providing verifiable citations for AI-extracted requirements.
- **Asynchronous Task Resilience**: Long-running document parsing and LLM calls run on Celery backed by Redis. If Celery or Redis is unavailable during local testing, workflows record graceful failure states rather than unhandled system exceptions.
- **Mock AI Gateway**: To allow automated testing and continuous integration without external API keys, a deterministic `MockLLMProvider` is embedded in the AI framework, simulating extraction of functional, regulatory, and data integrity requirements with quality flags.
