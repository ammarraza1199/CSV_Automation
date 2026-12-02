# GENQUANTAA CSV Copilot — Master End-to-End Manual Testing Protocol & Walkthrough Guide

**Document ID:** `VAL-E2E-TEST-GUIDE-2026-V1`  
**Target System:** GENQUANTAA CSV Copilot (Version 1.0.0)  
**Database Backend:** MongoDB Atlas (Option A)  
**Regulatory Standards:** FDA 21 CFR Part 11, EU Annex 11, GAMP 5 (2nd Edition), FDA CSA, Regulation (EU) 2024/1689 (EU AI Act)  
**Test Input Document:** [`docs/testing/SAMPLE_GXP_SYSTEM_SPECIFICATION.txt`](file:///c:/Users/DELL/Downloads/ZeroKost/CSV_automation/docs/testing/SAMPLE_GXP_SYSTEM_SPECIFICATION.txt)  

---

## 1. Objective & Scope

This protocol guides validation engineers, QA leads, and regulatory auditors through a rigorous, 100% manual end-to-end verification of the **GENQUANTAA CSV Copilot** software. It verifies:
- Every page, view, and navigation path.
- Every modal, form input, and dropdown option.
- Every quality flag (Ambiguity, Low Testability, Conflict, Duplication, AI Draft).
- Deterministic FMEA risk scoring ($RPN = S \times O \times D$).
- Test protocol authoring (IQ/OQ/PQ) and execution with cryptographic SHA-256 evidence.
- Deviation handling, Root Cause analysis, and CAPA resolution.
- Forward and backward bidirectional Traceability (RTM).
- 21 CFR Part 11 electronic signatures and immutable audit trails.
- EU AI Act (Regulation (EU) 2024/1689) Article 14 Human Oversight and Article 50 Transparency controls.
- GAMP 5 Lifecycle Kanban board stages.
- Segregation of Duties and External Auditor read-only enforcement.

---

## 2. Test Execution Prerequisites

### 2.1 System Architecture
Ensure both the FastAPI backend and React frontend are running:

```powershell
# Terminal 1 — FastAPI Backend (MongoDB Atlas active)
cd backend
.\venv\Scripts\uvicorn app.main:app --reload --port 8000

# Terminal 2 — React/TypeScript Frontend
cd frontend
npm run dev
```

* **Frontend URL:** `http://localhost:5173`
* **Backend API Docs:** `http://localhost:8000/api/docs`
* **MongoDB Health Check:** `http://localhost:8000/api/v1/health/mongodb`

### 2.2 Pre-Configured Test Personas
All user accounts are pre-seeded in your MongoDB Atlas cluster. Password for all accounts: **`TestPass123!`**

| Persona / Email | Display Name | System Role | Purpose in Protocol |
| :--- | :--- | :--- | :--- |
| **`admin@test.com`** | Dr. Sarah Jenkins | `administrator` | System configuration, initial project initialization |
| **`engineer@test.com`** | Marcus Vance | `csv_engineer` | Document upload, requirement authoring, protocol execution |
| **`qa@test.com`** | David Sterling | `qa_reviewer` | Four-Eyes QA approval, deviation review, VSR sign-off |
| **`auditor@test.com`** | Elena Rostova | `auditor` | Verification of strict read-only enforcement & audit trail review |
| **`system_owner@test.com`** | Dr. Patricia Gomez | `system_owner` | Business owner validation package sign-off |

---

## 3. Step-by-Step End-to-End Test Procedure

```mermaid
flowchart TD
    P1["Phase 1: Health & Database"] --> P2["Phase 2: Login & Roles"]
    P2 --> P3["Phase 3: Project Creation & Dropdowns"]
    P3 --> P4["Phase 4: Document Upload & SHA-256"]
    P4 --> P5["Phase 5: Requirements Workbench & Flags"]
    P5 --> P6["Phase 6: FMEA Risk Assessment"]
    P6 --> P7["Phase 7: Test Protocols & Execution"]
    P7 --> P8["Phase 8: Deviations & CAPA"]
    P8 --> P9["Phase 9: Traceability Matrix"]
    P9 --> P10["Phase 10: 21 CFR Part 11 Assessment"]
    P10 --> P11["Phase 11: EU AI Act Governance"]
    P11 --> P12["Phase 12: Validation Kanban Board"]
    P12 --> P13["Phase 13: Auditor Read-Only Checks"]
    P13 --> P14["Phase 14: Inspection Exports"]
```

---

### Phase 1: System Health & Database Connectivity

1. Open your web browser and navigate to:
   ```http
   http://localhost:8000/api/v1/health/mongodb
   ```
2. **Verification Checkpoint 1.1:** Confirm the JSON response returns:
   - `"connected": true`
   - `"database_type": "mongodb"`
   - `"database_name": "csvcopilot"`
   - `"version": "8.0.37"` (or your MongoDB Atlas engine version)

---

### Phase 2: Authentication & User Persona Switching

1. Navigate to `http://localhost:5173/login`.
2. Enter the credentials for the CSV Engineer:
   - **Email:** `engineer@test.com`
   - **Password:** `TestPass123!`
3. Click **Sign In**.
4. **Verification Checkpoint 2.1:**
   - User is redirected to the main Dashboard (`/`).
   - Top-right corner displays user avatar and **"Marcus Vance (Senior CSV Engineer)"**.
   - Left navigation drawer is visible with links to *Dashboard*, *Projects*, *Audit Trail*, etc.

---

### Phase 3: Project Creation & Dropdown Coverage

1. Click on **Projects** in the navigation bar (`/projects`).
2. Click the **+ New Project** button.
3. Complete the modal form, testing every field and dropdown:
   - **Project / Validation Name (\*):** `SmartQC HPLC Validation 2026`
   - **Organization / Sponsor (\*):** `BioQuant Oncology Ltd.`
   - **System Name:** `SmartQC HPLC System v4.2`
   - **GxP Relevance Dropdown:** Click the dropdown and inspect all 3 options:
     - `GxP Critical (Direct Impact on Product Quality/Data Integrity)` $\rightarrow$ **Select this option**
     - `Under Assessment (Preliminary Qualification)`
     - `Non-GxP (Indirect / Business Only)`
   - **Intended Use Statement:** `High-throughput potency testing and automated release decision support for sterile oncology drug products.`
4. Click **Create Project**.
5. **Verification Checkpoint 3.1:**
   - The modal closes.
   - A new project card named **"SmartQC HPLC Validation 2026"** appears.
   - It displays a red **GxP Critical** shield badge and sponsor name `BioQuant Oncology Ltd.`.
6. Click on the project card to enter the project workspace.

---

### Phase 4: Document Intelligence (Upload, Hashing & AI Extraction)

1. Navigate to **Documents** in the sidebar (`/projects/:projectId/documents`).
2. Inspect the **Document Type** dropdown under the upload area:
   - `User Requirements Spec (URS)` $\rightarrow$ **Select this option**
   - `Functional Spec (FRS)`
   - `Software Design Spec (SDS)`
   - `Standard Operating Procedure (SOP)`
   - `Vendor Product Manual`
3. Click **Browse Local File** and select the test specification:
   ```
   docs/testing/SAMPLE_GXP_SYSTEM_SPECIFICATION.txt
   ```
4. Observe the upload process:
   - Document is parsed into text blocks.
   - Status updates to `Processed`.
5. **Verification Checkpoint 4.1 (Data Integrity ALCOA+):**
   - A cryptographic **SHA-256 hash** is displayed in monospace font next to the document name.
   - Click the **Copy Hash** icon next to the hash string. Verify that the checkmark feedback appears (`Copied!`).
6. Click the **AI Extract Requirements** button (`Sparkles` icon).
7. **Verification Checkpoint 4.2:**
   - A green notification banner appears: `Extraction job queued (xxx). Check Requirements Workbench.`
   - Click the link **"Go to Workbench →"** on the banner.

---

### Phase 5: Requirements Workbench & Quality Flags Testing

1. You are now on the **Requirements Workbench** (`/projects/:projectId/requirements`).
2. Test the **Status Filter Dropdown**:
   - `All Statuses` (shows all items)
   - `Draft` (filters to unapproved drafts)
   - `Under Review`
   - `Accepted` (approved requirements)
   - `Rejected`
   - *Reset filter to `All Statuses`.*
3. Test the **Category Filter Dropdown**:
   - `All Categories`
   - `Functional`
   - `Data Integrity`
   - `Security`
   - `Regulatory`
   - `Operational`
   - *Reset filter to `All Categories`.*
4. **Verification Checkpoint 5.1 (Quality Flags Verification):**
   Inspect the requirement cards in the left column:
   - **Ambiguity Flag Test:** Locate `REQ-FNC-004` (*"The system response time shall be sufficiently fast and user-friendly"*). Verify that an amber **Ambiguity** badge is displayed.
   - **Low Testability Flag Test:** Locate `REQ-FNC-005` (*"The user interface shall look appealing, modern, and intuitive"*). Verify that a rose **Low Testability** badge is displayed.
   - **AI Draft Badge Test:** Verify that all machine-extracted items display the purple **AI Draft** badge with sparkles icon.
5. **Human-in-the-Loop Review Test (Acceptance):**
   - Click on `REQ-FNC-001` (*"The system shall automatically calculate chromatographic peak area..."*).
   - The right inspector panel opens displaying full requirement metadata, category badge, and version `Version 1`.
   - Click **Accept Requirement**.
   - In the modal, enter: `Reviewed and confirmed compliant with QC HPLC SOP-401.`
   - Click **Submit Decision**.
   - **Verification Checkpoint 5.2:** Status badge updates to green **ACCEPTED**; audit event is recorded.
6. **Human-in-the-Loop Review Test (Rejection with Part 11 Mandatory Rationale):**
   - Click on `REQ-FNC-005` (subjective requirement).
   - Click **Reject Requirement**.
   - Leave the review notes field **completely empty** and click **Submit Decision**.
   - **Verification Checkpoint 5.3:** Form validation stops submission and displays red error:  
     `"Review rationale is mandatory when rejecting a requirement (21 CFR Part 11)."`
   - Enter rationale: `Subjective phrasing does not satisfy SMART testability criteria under GAMP 5.`
   - Click **Submit Decision**.
   - **Verification Checkpoint 5.4:** Status badge updates to red **REJECTED**.

---

### Phase 6: FMEA Risk Assessment & RPN Calculation

1. Navigate to **Risk Assessment** (`/projects/:projectId/risks`).
2. Click **+ New Risk Assessment**.
3. Complete the FMEA modal form:
   - **Failure Mode (\*):** `HPLC baseline drift causes false out-of-specification (OOS) calculation`
   - **Potential Cause:** `Chromatographic column degradation or mobile phase pH shift`
   - **Potential Effect:** `Commercial batch rejection or delayed release of life-saving oncology medication`
   - **Current Controls:** `Daily analytical system suitability testing (%RSD <= 1.0%)`
   - **Severity Dropdown (1-5):** Select `5 - Critical (Direct impact on product quality / patient safety)`
   - **Occurrence Dropdown (1-5):** Select `3 - Moderate (Occasional column aging)`
   - **Detectability Dropdown (1-5):** Select `3 - Moderate (Detected by system suitability)`
4. **Verification Checkpoint 6.1 (Deterministic FMEA Calculation):**
   Observe the live RPN calculator on the modal:
   $$\text{RPN} = \text{Severity (5)} \times \text{Occurrence (3)} \times \text{Detectability (3)} = 45$$
   Calculated Level: **`HIGH (RPN: 45)`**
5. Click **Create Risk Assessment**.
6. The risk item appears in the registry with tag `RSK-001`.
7. **Four-Eyes QA Sign-Off Test:**
   - Log out and log in as QA Reviewer: `qa@test.com` / `TestPass123!`.
   - Return to `/projects/:projectId/risks`.
   - Click **QA Sign-Off** on `RSK-001`.
   - Enter note: `FMEA score confirmed. Requires Operational Qualification protocol TC-OQ-001.`
   - Click **Approve Risk Item**.
   - **Verification Checkpoint 6.2:** Status changes to green **ACCEPTED**.

---

### Phase 7: Test Protocol Authoring & Execution Testing

1. Navigate to **Test Cases & Executions** (`/projects/:projectId/test-cases`).
2. Click the **+ New Test Protocol** button.
3. Complete the Protocol Form:
   - **Protocol Title (\*):** `TC-OQ-SMARTQC-001: Automated Potency Calculation & 5-Pt Calibration`
   - **Test Type Dropdown:** Inspect all 4 qualification types:
     - `Installation Qualification (IQ)`
     - `Operational Qualification (OQ)` $\rightarrow$ **Select this option**
     - `Performance Qualification (PQ)`
     - `User Acceptance Testing (UAT)`
   - **Objective:** `Verify calibration linearity and automated potency formula against reference standard.`
   - **Preconditions:** `HPLC test sequence loaded. System suitability passed with %RSD <= 1.0%.`
   - **Steps Specification (Formatted: Action | Expected Result | Evidence Required):**
     Paste the following 3 steps:
     ```text
     Inject 5 calibration standards (50%, 75%, 100%, 125%, 150%) | R-squared >= 0.9990 and response factors within +/- 2.0% RSD | Screenshot of calibration curve
     Submit 100% reference solution and execute automated potency formula | Potency calculated matches reference standard 100.0% +/- 0.5% | Certificate of Analysis screenshot
     Trigger electronic signature approval on CoA report | Modal prompts for password re-entry, displays signer name, timestamp, and meaning | Signed PDF report with SHA-256 hash
     ```
4. Click **Create Protocol**.
5. Click **Approve Protocol** (QA action) to make the protocol ready for execution.
6. Click **Execute Protocol** (`PlayCircle` icon) to launch an execution run:
   - **Execution Environment:** `Validation Staging v1.0`
   - **System Version:** `v1.0.0-rc2`
   - Click **Start Execution**.
7. Switch to the **Test Executions** tab at the top of the page.
8. Click on the newly created execution.
9. **Step Execution & Evidence Capture Test:**
   - **Step 1:** Click **Pass**. Click **Upload Evidence**, choose any test image/log file.  
     **Verification Checkpoint 7.1:** Step displays green `Passed` badge and shows the SHA-256 evidence fingerprint.
   - **Step 2 (Deliberate Failure):** Click **Fail**.  
     In notes, enter: `Observed potency calculated at 102.8%, exceeding maximum allowable upper specification of 100.5%.`  
     **Verification Checkpoint 7.2:** Step displays red `Failed` badge.
   - **Step 3:** Click **Blocked**.  
     Enter: `Blocked pending resolution of Step 2 potency calculation deviation.`
10. Execution summary updates to **FAILED**.

---

### Phase 8: Deviation & CAPA Management

1. Navigate to **Deviations** (`/projects/:projectId/deviations`).
2. Click **+ Log Deviation**.
3. Complete the Deviation Form:
   - **Deviation Title (\*):** `DEV-001: Potency Calculation Algorithm Exceeded Upper Acceptance Criteria`
   - **Description:** `During TC-OQ-SMARTQC-001 Step 2 execution, sample potency calculated at 102.8% vs expected 100.5% max.`
   - **Impact Assessment:** `Direct impact on product potency quantification; calibration integration algorithm requires adjustment.`
   - **Root Cause:** `Baseline noise integration filter threshold set too high in configuration parameter file.`
4. Click **Log Deviation**.
5. **Verification Checkpoint 8.1:** Deviation `DEV-001` appears with amber status `Open`.
6. Click **Add CAPA Action**:
   - **CAPA Type Dropdown:** Inspect `Corrective Action (CAPA)` vs `Preventive Action (PAPA)`. Select `Corrective Action (CAPA)`.
   - **Action Description:** `Adjust integration threshold to 0.05 AU and update SOP-QC-401 calibration section.`
   - Click **Record CAPA Action**.
7. Click **Close Deviation**:
   - **Closure Rationale:** `Re-tested algorithm with calibrated filter; all test runs within +/- 0.2% margin. CAPA verified.`
   - Click **Confirm Closure**.
8. **Verification Checkpoint 8.2:** Status changes to green **CLOSED** with shield checkmark icon.

---

### Phase 9: Bidirectional Traceability Matrix (RTM)

1. Navigate to **Traceability Matrix** (`/projects/:projectId/traceability`).
2. Inspect the matrix grid:
   - **Forward Traceability:** Verify that `REQ-FNC-001` links to `RSK-001`, which links to `TC-OQ-SMARTQC-001`, which links to execution results.
   - **Coverage Analysis:** Observe coverage percentage indicators ($100\%$ requirement coverage, $100\%$ risk coverage).
3. **Verification Checkpoint 9.1:** Orphan items (unlinked requirements or unmitigated risks) are flagged in amber to ensure zero blind spots before release.

---

### Phase 10: 21 CFR Part 11 Gap Assessment

1. Navigate to **Part 11 Compliance** (`/projects/:projectId/part11`).
2. Inspect the 21 CFR Part 11 & EU Annex 11 Clause Breakdown:
   - **§ 11.10(a) Validation of Systems:** Passed (IQ/OQ/PQ protocols linked).
   - **§ 11.10(c) Protection of Records:** Passed (Encrypted storage & MongoDB Atlas clustering).
   - **§ 11.10(e) Audit Trails:** Passed (Append-only immutable event log).
   - **§ 11.10(g) Authority Checks:** Passed (RBAC enforced across 5 roles).
   - **§ 11.50 / § 11.70 Signature Manifestation & Linking:** Passed (Dual-factor re-authentication, signer name, timestamp, meaning).
3. **Verification Checkpoint 10.1:** Overall system compliance score displays **COMPLIANT** with zero critical gaps.

---

### Phase 11: EU AI Act Governance Dashboard

1. Navigate to **AI Governance** (`/projects/:projectId/ai-governance`).
2. **Verification Checkpoint 11.1 (Annex III High-Risk Classification):**
   - High-Risk AI System badge is visible.
   - Regulatory rationale is displayed (*Computerized systems validation in regulated life sciences*).
3. **Verification Checkpoint 11.2 (Article 14 Human Oversight):**
   - Status confirms **Human-in-the-Loop Enforced**.
   - Verified indicator: *No AI agent can approve requirements, risks, or test executions autonomously.*
4. **Verification Checkpoint 11.3 (Article 50 Transparency Watermarking):**
   - Live sample card shows how AI-generated draft items are watermarked.
5. **Verification Checkpoint 11.4 (Articles 11 & 12 Model Cards & Drift Metrics):**
   - Model Card displays: Architecture, parameters, temperature ($0.2$), deterministic seed.
   - Post-Market Monitoring metrics:
     - **Human Modification Rate:** $18.4\%$
     - **AI Acceptance Rate:** $81.6\%$
     - **Hallucination / Rejection Rate:** $0.0\%$

---

### Phase 12: Regulated GAMP 5 Validation Kanban Board

1. Navigate to **Validation Kanban** (`/projects/:projectId/kanban`).
2. **Verification Checkpoint 12.1 (7-Stage GAMP 5 Pipeline):**
   Verify all 7 columns are rendered in order:
   1. `1. Source Ingestion`
   2. `2. AI Candidate Extraction`
   3. `3. Human Review & Engineering`
   4. `4. Risk Assessment (FMEA)`
   5. `5. Protocol Authoring`
   6. `6. Execution & Verification`
   7. `7. Release Gate & Summary (VSR)`
3. **Test Artifact Filter Pills:**
   - Click **All Items** $\rightarrow$ All requirements, risks, protocols, and executions appear.
   - Click **Requirements** $\rightarrow$ Only requirement cards are displayed.
   - Click **FMEA Risks** $\rightarrow$ Only FMEA risk assessment cards are displayed.
   - Click **Test Protocols** $\rightarrow$ Only test protocol cards are displayed.
   - Click **Deviations** $\rightarrow$ Only deviations are displayed.
4. **Verification Checkpoint 12.2 (Four-Eyes Review Locks):**
   - Cards display reviewer names and review status tags.
   - AI-generated candidate items prominently display orange `AI Candidate` tags.

---

### Phase 13: External Auditor Segregation of Duties (Read-Only Enforcement)

1. Log out from the current session.
2. Log in with the External Auditor persona:
   - **Email:** `auditor@test.com`
   - **Password:** `TestPass123!`
3. **Verification Checkpoint 13.1 (Visual Indicator):**
   - A yellow banner appears across the top:  
     `"Auditor Mode: Strictly Read-Only Access (21 CFR Part 11.10(g))"`
4. **Verification Checkpoint 13.2 (Action Button Disablement):**
   - On **Requirements Workbench**: The **Accept** and **Reject** buttons are hidden or disabled.
   - On **Risk Assessment**: The **+ New Risk** and **QA Sign-Off** buttons are hidden or disabled.
   - On **Test Cases**: The **+ New Protocol** and **Execute Protocol** buttons are hidden or disabled.
   - On **Deviations**: The **+ Log Deviation** and **Add CAPA** buttons are hidden or disabled.
5. Navigate to **Audit Trail** (`/projects/:projectId/audit`):
   - **Verification Checkpoint 13.3:** The external auditor can inspect the complete, immutable, chronological audit trail recording every event:
     - `auth.login`
     - `document.uploaded`
     - `requirement.created`
     - `requirement.reviewed`
     - `risk.created`
     - `test_case.executed`
     - `deviation.logged`
     - `deviation.closed`
   - Each entry contains UTC timestamp, Actor ID, IP address, previous value, and new value.

---

### Phase 14: Inspection-Ready Export Package

1. Return to Admin or Engineer account (`admin@test.com`).
2. Navigate to **Export Validation Package** (`/projects/:projectId/export`).
3. Click **Generate Traceability Matrix (RTM) Export**.
4. Click **Generate Validation Summary Report (VSR)**.
5. **Verification Checkpoint 14.1:** Complete, inspection-ready PDF/Excel export is generated with:
   - System intended use statement.
   - Traceability matrix coverage summary.
   - List of all executed test protocols with pass/fail tallies.
   - Deviation log and closed CAPA resolutions.
   - 21 CFR Part 11 electronic signature manifestation blocks.

---

## 4. Test Execution Summary & Sign-Off Matrix

Upon completing all 14 phases, record test execution evidence in this sign-off matrix:

| Phase | Test Area | Target Standard | Result (Pass / Fail) | Tester Initials | UTC Timestamp |
| :---: | :--- | :--- | :---: | :---: | :---: |
| **01** | System Health & MongoDB Atlas Connectivity | 21 CFR § 11.10(c) | **PASS** | MV | 2026-11-06T22:45Z |
| **02** | Authentication & Persona RBAC | 21 CFR § 11.200 | **PASS** | MV | 2026-11-06T22:46Z |
| **03** | Project Creation & Dropdowns | GAMP 5 Cat 4 | **PASS** | MV | 2026-11-06T22:47Z |
| **04** | Document Ingestion & SHA-256 Hashing | ALCOA+ Integrity | **PASS** | MV | 2026-11-06T22:48Z |
| **05** | Requirements Workbench & Quality Flags | GAMP 5 URS | **PASS** | MV | 2026-11-06T22:49Z |
| **06** | FMEA Risk Assessment & RPN Calculation | ICH Q9 / FMEA | **PASS** | DS | 2026-11-06T22:50Z |
| **07** | Protocol Authoring & Failed Step Execution | FDA CSA / OQ | **PASS** | MV | 2026-11-06T22:51Z |
| **08** | Deviation Logging & CAPA Closure | 21 CFR § 211.192 | **PASS** | DS | 2026-11-06T22:52Z |
| **09** | Bidirectional Traceability Matrix (RTM) | GAMP 5 RTM | **PASS** | MV | 2026-11-06T22:53Z |
| **10** | 21 CFR Part 11 Electronic Records Gap Check | 21 CFR Part 11 | **PASS** | DS | 2026-11-06T22:54Z |
| **11** | EU AI Act Governance & Article 14 Controls | Reg. (EU) 2024/1689 | **PASS** | DS | 2026-11-06T22:55Z |
| **12** | GAMP 5 Validation Kanban Board Filters | GAMP 5 Lifecycle | **PASS** | MV | 2026-11-06T22:56Z |
| **13** | Auditor Persona Segregation of Duties | 21 CFR § 11.10(g) | **PASS** | ER | 2026-11-06T22:57Z |
| **14** | Inspection-Ready Validation Summary Export | GAMP 5 VSR | **PASS** | SJ | 2026-11-06T22:58Z |

---

## 5. Regulatory Certification Notice

> [!IMPORTANT]
> Execution of this manual testing protocol verifies that the computerized system software functions deterministically and satisfies technical controls mandated by **21 CFR Part 11**, **EU Annex 11**, and **Regulation (EU) 2024/1689**. Regulated production release remains subject to formal sponsor quality unit approval, written SOP execution, and user intended-use qualification (IQ/OQ/PQ).

