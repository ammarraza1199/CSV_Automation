"""
Supported Document Types and Categories for Pharmaceutical Document Compliance Intelligence.
Supports 35+ document types spanning:
- CSV and Validation Documents
- Pharmaceutical Quality Documents
- Security and AI Documents
- Other / Unclassified
"""
from typing import Dict, List, TypedDict

class DocTypeMeta(TypedDict):
    code: str
    label: str
    category: str
    description: str
    suggested_standards: List[str]

DOCUMENT_CATEGORIES = {
    "CSV_VALIDATION": "Computer System Validation & Qualification",
    "PHARMA_QUALITY": "Pharmaceutical Quality Management System",
    "SECURITY_AI": "Cybersecurity, Infrastructure & AI Governance",
    "OTHER": "Other Regulated Documents",
}

DOCUMENT_TYPES: Dict[str, DocTypeMeta] = {
    # --- CSV and Validation Documents ---
    "CSV_SOP": {
        "code": "CSV_SOP",
        "label": "Computer System Validation SOP",
        "category": "CSV_VALIDATION",
        "description": "Standard operating procedure defining validation methodology, roles, and lifecycle requirements.",
        "suggested_standards": ["GAMP_5_ED2", "EU_ANNEX_11", "CFR_21_PART_11"]
    },
    "CSV_PLAN": {
        "code": "CSV_PLAN",
        "label": "Computer System Validation Plan (VP)",
        "category": "CSV_VALIDATION",
        "description": "Defines project validation scope, risk strategy, deliverables, acceptance criteria, and governance.",
        "suggested_standards": ["GAMP_5_ED2", "EU_ANNEX_11", "CFR_21_PART_11", "ICH_Q9_R1"]
    },
    "VMP": {
        "code": "VMP",
        "label": "Validation Master Plan (VMP)",
        "category": "CSV_VALIDATION",
        "description": "Site-wide or program-level master plan coordinating all qualification and validation programs.",
        "suggested_standards": ["GAMP_5_ED2", "EU_ANNEX_11", "ICH_Q9_R1"]
    },
    "URS": {
        "code": "URS",
        "label": "User Requirement Specification (URS)",
        "category": "CSV_VALIDATION",
        "description": "Authoritative business, compliance, data integrity, and operational requirements from system users.",
        "suggested_standards": ["GAMP_5_ED2", "CFR_21_PART_11", "EU_ANNEX_11", "ALCOA_PLUS"]
    },
    "FRS": {
        "code": "FRS",
        "label": "Functional Requirement Specification (FRS)",
        "category": "CSV_VALIDATION",
        "description": "Detailed functional requirements describing system responses, workflow rules, and data handling.",
        "suggested_standards": ["GAMP_5_ED2", "CFR_21_PART_11", "EU_ANNEX_11"]
    },
    "DS": {
        "code": "DS",
        "label": "Design Specification (DS / FDS / DDS)",
        "category": "CSV_VALIDATION",
        "description": "Technical design detailing system architecture, database schema, interfaces, and security modules.",
        "suggested_standards": ["GAMP_5_ED2", "NIST_CSF_2"]
    },
    "CS": {
        "code": "CS",
        "label": "Configuration Specification (CS)",
        "category": "CSV_VALIDATION",
        "description": "Parameters, roles, workflow settings, and business rule configurations for GAMP Category 4 systems.",
        "suggested_standards": ["GAMP_5_ED2", "CFR_21_PART_11"]
    },
    "IQ": {
        "code": "IQ",
        "label": "Installation Qualification (IQ)",
        "category": "CSV_VALIDATION",
        "description": "Protocol and execution record verifying hardware, network, software prerequisites, and installation.",
        "suggested_standards": ["GAMP_5_ED2", "EU_ANNEX_11"]
    },
    "OQ": {
        "code": "OQ",
        "label": "Operational Qualification (OQ)",
        "category": "CSV_VALIDATION",
        "description": "Protocol and execution record verifying functional requirements, boundary tests, and alarms.",
        "suggested_standards": ["GAMP_5_ED2", "CFR_21_PART_11", "EU_ANNEX_11"]
    },
    "PQ": {
        "code": "PQ",
        "label": "Performance Qualification (PQ / UAT)",
        "category": "CSV_VALIDATION",
        "description": "Protocol and execution record verifying end-to-end business workflows and process capability.",
        "suggested_standards": ["GAMP_5_ED2", "EU_ANNEX_11"]
    },
    "VSR": {
        "code": "VSR",
        "label": "Validation Summary Report (VSR)",
        "category": "CSV_VALIDATION",
        "description": "Formal conclusion of validation lifecycle reviewing test results, deviations, and release status.",
        "suggested_standards": ["GAMP_5_ED2", "EU_ANNEX_11", "CFR_21_PART_11"]
    },
    "RTM": {
        "code": "RTM",
        "label": "Requirements Traceability Matrix (RTM)",
        "category": "CSV_VALIDATION",
        "description": "Bidirectional verification matrix mapping URS to FRS, Risks, Test Protocols, and Deviations.",
        "suggested_standards": ["GAMP_5_ED2", "EU_ANNEX_11"]
    },
    "SRA": {
        "code": "SRA",
        "label": "System Risk Assessment (SRA)",
        "category": "CSV_VALIDATION",
        "description": "Risk assessment identifying failure modes, GxP impact, data integrity risks, and controls.",
        "suggested_standards": ["ICH_Q9_R1", "GAMP_5_ED2", "EU_ANNEX_11"]
    },
    "SUPPLIER_ASSESSMENT": {
        "code": "SUPPLIER_ASSESSMENT",
        "label": "Supplier / Vendor Assessment",
        "category": "CSV_VALIDATION",
        "description": "Evaluation of software vendor quality management system, development lifecycle, and support.",
        "suggested_standards": ["GAMP_5_ED2", "EU_ANNEX_11"]
    },
    "CHANGE_CONTROL": {
        "code": "CHANGE_CONTROL",
        "label": "Change Control Record",
        "category": "CSV_VALIDATION",
        "description": "Formal change assessment evaluating impact on validated state, regulatory status, and testing.",
        "suggested_standards": ["GAMP_5_ED2", "EU_ANNEX_11", "CFR_21_PART_11"]
    },
    "PERIODIC_REVIEW": {
        "code": "PERIODIC_REVIEW",
        "label": "Periodic Review Report",
        "category": "CSV_VALIDATION",
        "description": "Routine evaluation verifying continued compliance, maintenance of validated state, and audit trails.",
        "suggested_standards": ["GAMP_5_ED2", "EU_ANNEX_11"]
    },

    # --- Pharmaceutical Quality Documents ---
    "SOP": {
        "code": "SOP",
        "label": "Standard Operating Procedure (SOP)",
        "category": "PHARMA_QUALITY",
        "description": "Authorized procedure establishing standard operational practices and responsibilities.",
        "suggested_standards": ["ICH_Q10", "ALCOA_PLUS"]
    },
    "QMS_DOC": {
        "code": "QMS_DOC",
        "label": "Quality Management System Policy/Manual",
        "category": "PHARMA_QUALITY",
        "description": "High-level quality policy, manual, or governance standard.",
        "suggested_standards": ["ICH_Q10", "ICH_Q9_R1"]
    },
    "CAPA": {
        "code": "CAPA",
        "label": "CAPA Record / Investigation",
        "category": "PHARMA_QUALITY",
        "description": "Corrective and preventive action plan addressing root causes and effectiveness checks.",
        "suggested_standards": ["ICH_Q10", "ICH_Q9_R1"]
    },
    "DEVIATION_REPORT": {
        "code": "DEVIATION_REPORT",
        "label": "Deviation / Non-Conformance Report",
        "category": "PHARMA_QUALITY",
        "description": "Documentation and impact assessment of an unplanned event or test failure.",
        "suggested_standards": ["ICH_Q10", "EU_ANNEX_11"]
    },
    "AUDIT_REPORT": {
        "code": "AUDIT_REPORT",
        "label": "Quality Audit Report",
        "category": "PHARMA_QUALITY",
        "description": "Internal or external audit inspection report documenting findings, observations, and responses.",
        "suggested_standards": ["ICH_Q10", "EU_ANNEX_11", "CFR_21_PART_11"]
    },
    "QRA": {
        "code": "QRA",
        "label": "Quality Risk Assessment (QRA)",
        "category": "PHARMA_QUALITY",
        "description": "Formal QRM report assessing process, contamination, cross-contamination, or product risks.",
        "suggested_standards": ["ICH_Q9_R1", "ICH_Q10"]
    },
    "BMR": {
        "code": "BMR",
        "label": "Batch Manufacturing Record (BMR / EBR)",
        "category": "PHARMA_QUALITY",
        "description": "Controlled record of pharmaceutical batch execution, critical process parameters, and sign-offs.",
        "suggested_standards": ["ALCOA_PLUS", "CFR_21_PART_11"]
    },
    "LAB_RECORD": {
        "code": "LAB_RECORD",
        "label": "Laboratory Record / Analytical Report",
        "category": "PHARMA_QUALITY",
        "description": "Analytical testing raw data, instrument sequence files, and certificates of analysis.",
        "suggested_standards": ["ALCOA_PLUS", "CFR_21_PART_11"]
    },
    "DATA_INTEGRITY": {
        "code": "DATA_INTEGRITY",
        "label": "Data Integrity Assessment",
        "category": "PHARMA_QUALITY",
        "description": "Evaluation of data flows against ALCOA+ principles, audit trail coverage, and vulnerabilities.",
        "suggested_standards": ["ALCOA_PLUS", "CFR_21_PART_11", "EU_ANNEX_11"]
    },
    "EQUIPMENT_QUAL": {
        "code": "EQUIPMENT_QUAL",
        "label": "Equipment Qualification Document",
        "category": "PHARMA_QUALITY",
        "description": "Qualification protocol or report for GMP laboratory or manufacturing equipment.",
        "suggested_standards": ["EU_ANNEX_15", "ICH_Q9_R1"]
    },
    "CALIBRATION": {
        "code": "CALIBRATION",
        "label": "Calibration Record",
        "category": "PHARMA_QUALITY",
        "description": "Measurement traceability, tolerance tests, and calibration certificates.",
        "suggested_standards": ["ICH_Q10", "ALCOA_PLUS"]
    },
    "TRAINING_RECORD": {
        "code": "TRAINING_RECORD",
        "label": "Training Record / Competency Matrix",
        "category": "PHARMA_QUALITY",
        "description": "Personnel qualification, training logs, and GxP role authorization evidence.",
        "suggested_standards": ["ICH_Q10", "CFR_21_PART_11"]
    },
    "TEMP_MONITOR": {
        "code": "TEMP_MONITOR",
        "label": "Temperature / Environmental Monitoring",
        "category": "PHARMA_QUALITY",
        "description": "Cleanroom, stability chamber, or cold-chain environmental logging records.",
        "suggested_standards": ["ALCOA_PLUS", "ICH_Q10"]
    },

    # --- Security and AI Documents ---
    "INFOSEC_RISK": {
        "code": "INFOSEC_RISK",
        "label": "Information Security Risk Assessment",
        "category": "SECURITY_AI",
        "description": "Assessment of confidentiality, integrity, and availability risks for IT assets.",
        "suggested_standards": ["NIST_CSF_2", "CFR_21_PART_11"]
    },
    "CYBERSECURITY": {
        "code": "CYBERSECURITY",
        "label": "Cybersecurity Assessment",
        "category": "SECURITY_AI",
        "description": "Vulnerability assessment, penetration test, or architecture threat analysis.",
        "suggested_standards": ["NIST_CSF_2"]
    },
    "ACCESS_CONTROL": {
        "code": "ACCESS_CONTROL",
        "label": "Access Control & Identity Policy",
        "category": "SECURITY_AI",
        "description": "Rules for user identification, authentication, MFA, and role-based permissions.",
        "suggested_standards": ["CFR_21_PART_11", "EU_ANNEX_11", "NIST_CSF_2"]
    },
    "DRP": {
        "code": "DRP",
        "label": "Disaster Recovery Plan (DRP)",
        "category": "SECURITY_AI",
        "description": "Procedures for backup restoration, failover, and disaster recovery testing.",
        "suggested_standards": ["GAMP_5_ED2", "EU_ANNEX_11", "NIST_CSF_2"]
    },
    "BCP": {
        "code": "BCP",
        "label": "Business Continuity Plan (BCP)",
        "category": "SECURITY_AI",
        "description": "Operational continuity procedures during prolonged system or infrastructure outages.",
        "suggested_standards": ["ICH_Q10", "NIST_CSF_2"]
    },
    "AI_GOV_POLICY": {
        "code": "AI_GOV_POLICY",
        "label": "AI Governance Policy",
        "category": "SECURITY_AI",
        "description": "Corporate policy governing AI/ML lifecycle, ethical standards, risk tiers, and oversight.",
        "suggested_standards": ["NIST_AI_RMF", "EU_AI_ACT"]
    },
    "AI_RISK": {
        "code": "AI_RISK",
        "label": "AI Model Risk Assessment",
        "category": "SECURITY_AI",
        "description": "Evaluation of AI model hallucinations, training bias, data drift, and autonomy risks.",
        "suggested_standards": ["NIST_AI_RMF", "EU_AI_ACT", "ICH_Q9_R1"]
    },
    "AI_VAL_REPORT": {
        "code": "AI_VAL_REPORT",
        "label": "AI Validation Report",
        "category": "SECURITY_AI",
        "description": "Comprehensive validation evidence for AI/ML algorithms, test datasets, and performance.",
        "suggested_standards": ["EU_AI_ACT", "NIST_AI_RMF", "GAMP_5_ED2"]
    },
    "MODEL_MONITOR": {
        "code": "MODEL_MONITOR",
        "label": "Model Monitoring & Drift Report",
        "category": "SECURITY_AI",
        "description": "Ongoing telemetry, drift tracking, and post-market surveillance of AI models in production.",
        "suggested_standards": ["EU_AI_ACT", "NIST_AI_RMF"]
    },

    # --- Other ---
    "OTHER": {
        "code": "OTHER",
        "label": "Other Regulated Document",
        "category": "OTHER",
        "description": "Document not explicitly classified into a predefined standard category.",
        "suggested_standards": ["ALCOA_PLUS"]
    }
}

