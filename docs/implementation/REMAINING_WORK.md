# GENQUANTAA CSV COPILOT — REMAINING WORK & QUALIFICATION ROADMAP

**Document ID:** GQ-CSV-REM-001  
**Version:** 1.0.0  
**Effective Date:** 2026-10-26  
**Status:** Approved Roadmap Specification  

---

## 1. Release Gate Assessment Summary

| Release Gate | Gate Description | Current Status | Supporting Evidence & Remaining Prerequisites |
| :--- | :--- | :--- | :--- |
| **Gate A** | Secure Foundation | **PASSED** | TASK-P0-01 through TASK-P0-06 verified; cross-tenant leakage blocked; secret validation enforced; path traversal mitigated. |
| **Gate B** | Core CSV Lifecycle | **PASSED** | FMEA risks, test protocols, test executions, evidence hashing, RTM compilation, deviations, and exports verified with real data. |
| **Gate C** | Part 11 Agent Baseline | **PASSED** | 17 controls mapped; 12 deliverables generated; 15/15 UAT acceptance tests passing; Four-Eyes approval enforced. |
| **Gate D** | Controlled Pilot Readiness | **CONDITIONAL** | Technical capabilities verified; organizational SOPs, user training, and formal pilot boundary agreement pending approval. |
| **Gate E** | Regulated-Use Qualification | **PENDING** | Requires formal organizational qualification execution (IQ/OQ/PQ) and FDA § 11.100 paper letter submission. |

---

## 2. Non-Code Organizational Prerequisite Checklist

While all technical features, database schemas, APIs, frontend screens, and automated tests are fully operational in code, regulatory compliance under FDA 21 CFR Part 11 and EU GMP Annex 11 mandates the completion of specific organizational and procedural prerequisites:

```mermaid
graph TD
    Code["Software Implementation<br/>(COMPLETE & VERIFIED)"] --> IQ["Installation Qualification (IQ)<br/>(Server & Database Validation)"]
    Code --> OQ["Operational Qualification (OQ)<br/>(Formal Protocol Execution)"]
    IQ --> Pilot["Controlled Pilot Release<br/>(Gate D)"]
    OQ --> Pilot
    Pilot --> SOP["Approved Validation SOPs<br/>(QA Sign-Off)"]
    SOP --> Letter["FDA § 11.100 Letter<br/>(Authorized Signatures Submission)"]
    Letter --> GxP["Full GxP Regulated Use<br/>(Gate E)"]
```

### 2.1 Formal Installation & Operational Qualification (IQ/OQ)
- **Responsible Role:** CSV Validation Lead & QA Reviewer.
- **Scope:** Execution of formal, paper-signed or qualified electronic IQ/OQ execution protocols on the target production infrastructure (AWS/GCP/On-Premise).
- **Prerequisite:** Freeze production infrastructure configuration and record hardware/OS baseline.

### 2.2 Standard Operating Procedures (SOPs)
- **Responsible Role:** Quality Assurance / Compliance Specialist.
- **Required SOPs:**
  1. *SOP-CSV-001:* Computerized System Validation Life Cycle and Risk Assessment Methodology.
  2. *SOP-SEC-002:* User Account Management, Password Complexity, and Deprovisioning.
  3. *SOP-AUD-003:* Periodic Audit Trail Review and Archival Procedures.
  4. *SOP-BCP-004:* Disaster Recovery, Backup Verification, and Business Continuity.

### 2.3 FDA 21 CFR § 11.100 Electronic Signature Certification
- **Responsible Role:** System Owner & Regulatory Affairs.
- **Scope:** Submission of a formal letter under 21 CFR § 11.100 certifying to the FDA Office of Regional Operations that electronic signatures used in the GENQUANTAA CSV Copilot are legally binding equivalents of handwritten signatures.

---

## 3. Recommended Next Implementation Actions

1. **Deploy Staging Pilot Environment:** Spin up disposable PostgreSQL 16 and Redis 7 clusters using the verified `docker-compose.yml`.
2. **Execute Multi-User User Acceptance Testing (UAT):** Conduct an interactive UAT session with actual QA reviewers and CSV engineers testing end-to-end authoring and Four-Eyes approvals.
3. **Establish Scheduled Backup Verification:** Implement automated daily database snapshots with periodic test restoration runs.
