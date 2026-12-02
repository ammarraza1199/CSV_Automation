# GENQUANTAA CSV COPILOT — RISK METHODOLOGY GUIDE
## Multi-Methodology Pharmaceutical Risk Management Specification

**System**: GENQUANTAA CSV COPILOT  
**Document Version**: 2.0.0-GxP  
**Governing Regulation**: ICH Q9(R1) Quality Risk Management, GAMP 5 Second Edition, ISO 14971  

---

## 1. Supported Methodologies Comparison

| Methodology | Primary Use Case in Pharma / CSV | Input Dimensions | Scoring Formula | Output Risk Tiers |
|---|---|---|---|---|
| **FMEA** | Component failure modes, custom software (GAMP 5), instruments | Severity ($S$), Occurrence ($O$), Detectability ($D$) | $RPN = S \times O \times D$ ($1 - 125$) | Critical ($RPN \ge 50$ or $S=5$), High ($RPN \ge 25$), Medium ($RPN \ge 10$), Low ($RPN < 10$) |
| **$5 \times 5$ Risk Matrix** | Commercial software (GAMP 3/4), vendor packages, IT infrastructure | Severity ($S$, 1-5), Likelihood ($L$, 1-5) | $\text{Score} = S \times L$ ($1 - 25$) | Critical ($\ge 20$ or $S=5$), High ($\ge 12$), Medium ($\ge 6$), Low ($< 6$) |
| **HAZOP** | Automated processing, fluidics, bioreactors, SCADA, DCS | Parameter, Guide Word, Consequence Severity ($S$), Likelihood ($L$) | $\text{HAZOP Score} = S \times L$ | Critical ($\ge 18$ or $S=5$), High ($\ge 12$), Medium ($\ge 6$), Low ($< 6$) |
| **Fault Tree Analysis (FTA)** | Catastrophic events, loss of audit trail, single point of failure | Basic Event Probabilities ($P_i$), Logic Gates (`AND`, `OR`) | AND: $\prod P_i$<br>OR: $1 - \prod (1 - P_i)$ | Critical ($P \ge 0.10$), High ($P \ge 0.03$), Medium ($P \ge 0.005$), Low ($P < 0.005$) |
| **HACCP** | Sterile manufacturing, contamination control, critical quality attributes | Process Step, Hazard, CCP Decision Tree, Severity ($S$) | $\text{Is CCP} \land S \ge 4 \implies \text{Critical}$ | Critical (CCP), High, Medium, Low |
| **Bowtie Analysis** | Major accident hazard, loss of containment, data breach | Threats, Consequences, Preventive Barriers ($P$), Recovery Barriers ($R$) | $\text{Barrier Deficit} = (2 \times S) - (P + R)$ | Critical ($\text{Deficit} \ge 4$ or $S=5 \land \text{Barriers} < 3$), High, Medium, Low |
| **Cybersecurity (NIST CSF 2.0)** | Cloud, SaaS, network infrastructure, identity management | CIA Impact ($I$), Threat Likelihood ($L$) | $\text{Cyber Score} = I \times L$ ($1 - 25$) | Critical ($\ge 20$ or $I=5$), High ($\ge 12$), Medium ($\ge 6$), Low ($< 6$) |
| **AI Risk (NIST AI RMF 1.0)** | Machine learning, generative AI, automated decision pipelines | Harm Severity ($S$), Autonomy Level ($A$), Human Oversight | $\text{Score} = S \times A + (\text{no HIL} ? 5 : 0)$ | Critical ($\ge 20$ or $S=5 \land \text{no HIL}$), High ($\ge 12$), Medium ($\ge 7$), Low ($< 7$) |

---

## 2. Methodology Details & Formulations

### 2.1 FMEA (Failure Mode and Effects Analysis)
- Preserves the existing 1-5 scoring scale.
- Calculated deterministic Risk Priority Number:
  $$RPN = \text{Severity} \times \text{Occurrence} \times \text{Detectability}$$
- Evaluates Pre-mitigation scores vs Post-mitigation residual scores to prove risk reduction under ICH Q9(R1).

### 2.2 $5 \times 5$ Risk Matrix Heatmap
- Standard 2D risk matrix widely used in pharmaceutical quality assurance.
- Categorized into color-coded zones:
  - **Red / Critical**: Unacceptable risk; mandatory mitigation prior to GxP release.
  - **Amber / High**: Significant risk; formal mitigation plan and QA review required.
  - **Blue / Medium**: Acceptable with monitored administrative controls.
  - **Green / Low**: Broadly acceptable; standard operating procedures sufficient.

### 2.3 HAZOP (Hazard and Operability Study)
- Structured technique using standard guide words:
  - `NO / NOT`: Complete negation of design intent (e.g., no flow, no authentication record).
  - `MORE`: Quantitative increase (e.g., higher pressure, excess records).
  - `LESS`: Quantitative decrease (e.g., insufficient volume, incomplete string).
  - `AS WELL AS`: Qualitative increase (e.g., extra impurities, unintended concurrent threads).
  - `PART OF`: Qualitative decrease (e.g., missing critical fields in audit trail).
  - `REVERSE`: Logical opposite (e.g., reverse direction, rollback failure).
  - `OTHER THAN`: Complete substitution (e.g., wrong material, corrupted binary).

### 2.4 Fault Tree Analysis (FTA)
- Deductive, top-down failure analysis:
  - Top Undesired Event represents system-level failure (e.g., "Undetected Corruption of Batch Manufacturing Record").
  - Logic gates combine basic failure events:
    - **AND Gate**: All input events must occur simultaneously.
    - **OR Gate**: Any single input event triggers the top event.
  - Computes minimal cut sets to identify single points of failure.

### 2.5 HACCP (Hazard Analysis Critical Control Point)
- Seven principles applied to pharmaceutical process validation:
  1. Conduct hazard analysis.
  2. Determine Critical Control Points (CCPs).
  3. Establish critical limits.
  4. Establish monitoring procedures.
  5. Establish corrective actions.
  6. Establish verification procedures.
  7. Establish record-keeping and documentation.

### 2.6 Bowtie Analysis
- High-level visualization linking causes, preventive barriers, top event, recovery barriers, and consequences.
- Evaluates barrier integrity and degradation factors (e.g. human fatigue, maintenance delays).

### 2.7 Cybersecurity Risk Assessment (NIST CSF 2.0)
- Analyzes threats across the 6 CSF functions: `GOVERN`, `IDENTIFY`, `PROTECT`, `DETECT`, `RESPOND`, `RECOVER`.
- Evaluates confidentiality, integrity, and availability impacts on GxP data.

### 2.8 AI Risk Assessment (NIST AI RMF 1.0)
- Evaluates risks unique to artificial intelligence and machine learning:
  - Algorithmic and demographic bias in training datasets.
  - Factuality drift and model hallucination.
  - Data poisoning and adversarial prompt injection.
  - Human oversight and Four-Eyes verification gates.

---

## 3. Unified Pharmaceutical Risk Register & Normalization

All risks across all 8 methodologies are normalized deterministically into four unified tiers:
- **`Critical`**
- **`High`**
- **`Medium`**
- **`Low`**

This enables pharmaceutical companies to maintain a consolidated site-wide or project-wide risk register meeting ICH Q9(R1) expectations, while utilizing the optimal methodology for each distinct subsystem.

