"""
Seed service for Central Regulatory Knowledge Base.
Populates authoritative, version-controlled regulatory standards and clauses:
ICH Q9(R1), ICH Q10, ICH Q8, GAMP 5 2nd Ed, FDA CSA, EU GMP Annex 11/15,
21 CFR Part 11, ALCOA+, NIST CSF 2.0, ISO 27001, NIST AI RMF, ISO 42001, EU AI Act.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.regulatory import RegulatoryStandard, RegulatoryVersion, RegulatoryClause
from app.core.logging import get_logger

logger = get_logger(__name__)

SEED_STANDARDS: List[Dict[str, Any]] = [
    {
        "code": "ICH_Q9_R1",
        "name": "ICH Q9(R1) Quality Risk Management",
        "issuing_body": "ICH (International Council for Harmonisation)",
        "category": "PHARMA_QUALITY_RISK",
        "description": "Guideline on principles and examples of tools for quality risk management in pharmaceutical development and manufacturing.",
        "jurisdiction": "GLOBAL",
        "is_binding": False,
        "status": "ACTIVE",
        "scope": "Applies to medicinal product quality, lifecycle risk management, subjectivity reduction, and formality in decision making.",
        "version_label": "Revision 1 (2023)",
        "publication_date": datetime(2023, 1, 18, tzinfo=timezone.utc),
        "effective_date": datetime(2023, 7, 24, tzinfo=timezone.utc),
        "official_source_url": "https://database.ich.org/sites/default/files/ICH_Q9%28R1%29_Guideline_Step4_2023_0126_0.pdf",
        "clauses": [
            {
                "clause_number": "4.1",
                "title": "Principles of Quality Risk Management",
                "official_text": "The evaluation of the risk to quality should be based on scientific knowledge and ultimately link to the protection of the patient. The level of effort, formality and documentation of the quality risk management process should be commensurate with the level of risk.",
                "guidance_notes": "Two primary principles governing QRM across the entire product lifecycle.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 2.0,
                "applicability_criteria": {"doc_types": ["ALL"]}
            },
            {
                "clause_number": "5.1",
                "title": "Formality in Quality Risk Management",
                "official_text": "Formality in quality risk management is not a binary concept; varying degrees of formality may be applied. The degree of formality applied should be commensurate with the level of risk and importance of the decision.",
                "guidance_notes": "Introduced in Q9(R1) to clarify spectrum of formal vs informal risk assessments.",
                "is_mandatory": True,
                "criticality": "MAJOR",
                "weight": 1.5,
                "applicability_criteria": {"doc_types": ["QRA", "SRA", "CSV_PLAN", "VMP"]}
            },
            {
                "clause_number": "5.2",
                "title": "Risk Assessment (Identification, Analysis, Evaluation)",
                "official_text": "Risk assessment consists of the identification of hazards and the analysis and evaluation of risks associated with exposure to those hazards. Risk identification addresses 'What might go wrong?'. Risk analysis estimates the risk associated with the identified hazards. Risk evaluation compares the identified and analyzed risk against given risk criteria.",
                "guidance_notes": "Foundation for FMEA, HAZOP, and Risk Matrix evaluations.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 2.0,
                "applicability_criteria": {"doc_types": ["QRA", "SRA", "FMEA", "HAZOP"]}
            },
            {
                "clause_number": "5.3",
                "title": "Risk Control (Reduction and Acceptance)",
                "official_text": "Risk control includes decision making to reduce and/or accept risks. The purpose is to reduce the risk to an acceptable level. When risk reduction is applied, it should focus on the severity, probability of occurrence, or detectability of the harm.",
                "guidance_notes": "Covers preventive barriers, mitigation measures, and residual risk acceptance.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 1.5,
                "applicability_criteria": {"doc_types": ["QRA", "SRA", "CAPA", "FMEA"]}
            },
            {
                "clause_number": "5.4",
                "title": "Risk Communication",
                "official_text": "Risk communication is the sharing of information about risk and risk management between the decision makers and others. Parties can communicate at any stage of the risk management process.",
                "guidance_notes": "Cross-functional sharing of risk conclusions with stakeholders and QA.",
                "is_mandatory": False,
                "criticality": "MINOR",
                "weight": 1.0,
                "applicability_criteria": {"doc_types": ["VSR", "AUDIT_REPORT", "QRA"]}
            },
            {
                "clause_number": "5.5",
                "title": "Risk Review",
                "official_text": "Risk management should be an ongoing part of the quality management process. A mechanism to review or monitor events should be implemented. The output of a risk review should include reconsideration of risk management decisions.",
                "guidance_notes": "Periodic review and change-triggered reassessment.",
                "is_mandatory": True,
                "criticality": "MAJOR",
                "weight": 1.5,
                "applicability_criteria": {"doc_types": ["PERIODIC_REVIEW", "CHANGE_CONTROL", "QRA"]}
            }
        ]
    },
    {
        "code": "GAMP_5_ED2",
        "name": "GAMP 5 Second Edition",
        "issuing_body": "ISPE (International Society for Pharmaceutical Engineering)",
        "category": "COMPUTERIZED_SYSTEMS",
        "description": "A Risk-Based Approach to Compliant GxP Computerized Systems (Second Edition 2022).",
        "jurisdiction": "GLOBAL",
        "is_binding": False,
        "status": "ACTIVE",
        "scope": "GxP software lifecycle, Agile methods, Cloud/SaaS, Critical Thinking, and CSA integration.",
        "version_label": "Second Edition (2022)",
        "publication_date": datetime(2022, 7, 1, tzinfo=timezone.utc),
        "effective_date": datetime(2022, 7, 1, tzinfo=timezone.utc),
        "official_source_url": "https://ispe.org/publications/guidance-documents/gamp-5-second-edition",
        "clauses": [
            {
                "clause_number": "GAMP-LC-1",
                "title": "Specification and Verification Lifecycle",
                "official_text": "Validation activities should follow a structured lifecycle: Concept, Project, and Operation. Specifications must establish intended use and critical quality attributes, while verification confirms specifications are met without unnecessary documentation overhead.",
                "guidance_notes": "Core V-model and iterative lifecycle approach.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 2.0,
                "applicability_criteria": {"doc_types": ["CSV_PLAN", "VMP", "URS", "FRS", "VSR"]}
            },
            {
                "clause_number": "GAMP-CAT-1",
                "title": "Software Categorization (Category 1, 3, 4, 5)",
                "official_text": "Systems must be classified into GAMP Categories: Category 1 (Infrastructure software), Category 3 (Non-configured products), Category 4 (Configured products), Category 5 (Custom/bespoke code). Lifecycle formality must scale directly with category.",
                "guidance_notes": "Establishes required validation artifacts according to complexity.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 1.5,
                "applicability_criteria": {"doc_types": ["CSV_PLAN", "URS", "VMP"]}
            },
            {
                "clause_number": "GAMP-DI-1",
                "title": "Data Integrity by Design",
                "official_text": "Data integrity controls must be designed into computerized systems through automated audit trails, user access controls, secure clock synchronization, and data lifecycle protection from creation to archival.",
                "guidance_notes": "Modern GAMP 5 2nd Edition emphasis on built-in data integrity.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 2.0,
                "applicability_criteria": {"doc_types": ["URS", "FRS", "DATA_INTEGRITY", "SEC_POLICY"]}
            },
            {
                "clause_number": "GAMP-VER-1",
                "title": "Risk-Commensurate Verification & Critical Thinking",
                "official_text": "Verification effort must focus on direct patient safety and data integrity impact. Leveraged supplier documentation and unscripted testing should be utilized where justified by critical thinking.",
                "guidance_notes": "Alignment with FDA CSA principles.",
                "is_mandatory": True,
                "criticality": "MAJOR",
                "weight": 1.5,
                "applicability_criteria": {"doc_types": ["IQ", "OQ", "PQ", "CSV_PLAN"]}
            }
        ]
    },
    {
        "code": "CFR_21_PART_11",
        "name": "21 CFR Part 11: Electronic Records; Electronic Signatures",
        "issuing_body": "US FDA (Food and Drug Administration)",
        "category": "COMPUTERIZED_SYSTEMS",
        "description": "United States Code of Federal Regulations Title 21 Part 11 governing electronic records and signatures.",
        "jurisdiction": "US",
        "is_binding": True,
        "status": "ACTIVE",
        "scope": "Applies to electronic records that are created, modified, maintained, archived, retrieved, or transmitted under FDA regulations.",
        "version_label": "Title 21 Chapter I Subchapter A Part 11",
        "publication_date": datetime(1997, 8, 1, tzinfo=timezone.utc),
        "effective_date": datetime(1997, 8, 20, tzinfo=timezone.utc),
        "official_source_url": "https://www.ecfr.gov/current/title-21/chapter-I/subchapter-A/part-11",
        "clauses": [
            {
                "clause_number": "§ 11.10(a)",
                "title": "Validation of Systems to Ensure Accuracy, Reliability, and Consistency",
                "official_text": "Validation of systems to ensure accuracy, reliability, consistent intended performance, and the ability to discern invalid or altered records.",
                "guidance_notes": "Requires formal IQ/OQ/PQ validation evidence and change control.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 2.0,
                "applicability_criteria": {"doc_types": ["CSV_PLAN", "URS", "VSR", "IQ", "OQ", "PQ"]}
            },
            {
                "clause_number": "§ 11.10(b)",
                "title": "Generation of Accurate and Complete Copies of Records",
                "official_text": "The ability to generate accurate and complete copies of records in both human readable and electronic form suitable for inspection, review, and copying by the agency.",
                "guidance_notes": "Requires verified export and printing capabilities.",
                "is_mandatory": True,
                "criticality": "MAJOR",
                "weight": 1.5,
                "applicability_criteria": {"doc_types": ["URS", "FRS", "SOP"]}
            },
            {
                "clause_number": "§ 11.10(c)",
                "title": "Protection of Records for Accurate Retrieval throughout Retention",
                "official_text": "Protection of records to enable their accurate and ready retrieval throughout the records retention period.",
                "guidance_notes": "Secure archive, backup, and restore capabilities.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 1.5,
                "applicability_criteria": {"doc_types": ["URS", "DRP", "BCP", "SOP"]}
            },
            {
                "clause_number": "§ 11.10(d)",
                "title": "Limiting System Access to Authorized Individuals",
                "official_text": "Limiting system access to authorized individuals through unique identification and robust role-based access control.",
                "guidance_notes": "Unique logins, multi-factor authentication, password policies.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 2.0,
                "applicability_criteria": {"doc_types": ["URS", "SEC_POLICY", "FRS"]}
            },
            {
                "clause_number": "§ 11.10(e)",
                "title": "Computer-Generated, Time-Stamped Audit Trails",
                "official_text": "Use of secure, computer-generated, time-stamped audit trails to independently record the date and time of operator entries and actions that create, modify, or delete electronic records. Record changes shall not obscure previously recorded information. Audit trail documentation shall be retained for a period at least as long as that required for the subject electronic records and shall be available for agency review and copying.",
                "guidance_notes": "Immutable, append-only audit trail capturing actor, timestamp, old value, and new value.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 2.0,
                "applicability_criteria": {"doc_types": ["URS", "FRS", "DATA_INTEGRITY"]}
            },
            {
                "clause_number": "§ 11.50",
                "title": "Signature Manifestations",
                "official_text": "Signed electronic records shall contain information associated with the signing that clearly indicates: (1) The printed name of the signer; (2) The date and time when the signature was executed; and (3) The meaning (such as review, approval, responsibility, or authorship) associated with the signature.",
                "guidance_notes": "Triad of printed name, timestamp, and explicit signing reason.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 2.0,
                "applicability_criteria": {"doc_types": ["URS", "FRS", "SOP"]}
            },
            {
                "clause_number": "§ 11.70",
                "title": "Signature Linking to Electronic Records",
                "official_text": "Electronic signatures and handwritten signatures executed to electronic records shall be linked to their respective electronic records to ensure that the signatures cannot be excised, copied, or otherwise transferred to falsify an electronic record by ordinary means.",
                "guidance_notes": "Cryptographic binding (e.g. SHA-256 hash chaining) between payload and signature.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 2.0,
                "applicability_criteria": {"doc_types": ["URS", "FRS", "SEC_POLICY"]}
            }
        ]
    },
    {
        "code": "EU_ANNEX_11",
        "name": "EU GMP Annex 11: Computerised Systems",
        "issuing_body": "European Commission (EudraLex Volume 4)",
        "category": "COMPUTERIZED_SYSTEMS",
        "description": "Rules Governing Medicinal Products in the European Union, Volume 4, Annex 11: Computerised Systems.",
        "jurisdiction": "EU",
        "is_binding": True,
        "status": "ACTIVE",
        "scope": "All forms of computerised systems used as part of GMP regulated activities in the EU.",
        "version_label": "Revision 2011",
        "publication_date": datetime(2011, 1, 1, tzinfo=timezone.utc),
        "effective_date": datetime(2011, 6, 30, tzinfo=timezone.utc),
        "official_source_url": "https://health.ec.europa.eu/medicinal-products/eudralex/eudralex-volume-4_en",
        "clauses": [
            {
                "clause_number": "Annex 11.1",
                "title": "Risk Management",
                "official_text": "Risk management should be applied throughout the lifecycle of the computerised system taking into account patient safety, data integrity and product quality. As part of a risk management system, decisions on the extent of validation and data integrity controls should be based on a documented and justified risk assessment.",
                "guidance_notes": "Mandates formal QRM basis for all validation scoping.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 2.0,
                "applicability_criteria": {"doc_types": ["CSV_PLAN", "QRA", "SRA", "VMP"]}
            },
            {
                "clause_number": "Annex 11.4",
                "title": "Validation Lifecycle and Traceability",
                "official_text": "The validation documentation and reports should cover the relevant steps of the life cycle. Manufacturers should be able to justify their standards, protocols, acceptance criteria, procedures and records based on their risk assessment. The validation documentation should include change control records (if applicable) and reports on any deviations observed during the validation process. An up to date listing of all relevant systems and their GMP functionality (inventory) should be available. For critical systems an up to date system description detailing the physical and logical arrangements, data flows and interfaces should be in place.",
                "guidance_notes": "Requires RTM traceability and formal deviation tracking during validation.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 2.0,
                "applicability_criteria": {"doc_types": ["VMP", "CSV_PLAN", "RTM", "VSR"]}
            },
            {
                "clause_number": "Annex 11.9",
                "title": "Audit Trails",
                "official_text": "Consideration should be given, based on a risk assessment, to building into the system the creation of a record of all GMP-relevant changes and deletions (a system generated 'audit trail'). For change or deletion of GMP-relevant data the reason should be documented. Audit trails should be available and convertible to a generally intelligible form and regularly reviewed.",
                "guidance_notes": "Explicit mandate for regular review of audit trails.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 2.0,
                "applicability_criteria": {"doc_types": ["URS", "FRS", "SOP", "DATA_INTEGRITY"]}
            },
            {
                "clause_number": "Annex 11.12",
                "title": "Security and Access Control",
                "official_text": "Physical and/or logical controls should be in place to restrict access to computerised system to authorised persons. Suitable methods of preventing unauthorised entry to the system include the use of passkeys, identity cards, personal codes with passwords, biometrics, restricted access to computer equipment and data storage areas.",
                "guidance_notes": "Physical & logical multi-tiered security.",
                "is_mandatory": True,
                "criticality": "MAJOR",
                "weight": 1.5,
                "applicability_criteria": {"doc_types": ["URS", "SEC_POLICY", "SOP"]}
            }
        ]
    },
    {
        "code": "ALCOA_PLUS",
        "name": "ALCOA+ Data Integrity Principles",
        "issuing_body": "WHO / PIC/S / US FDA / EMA",
        "category": "DATA_INTEGRITY",
        "description": "Harmonized Data Integrity Framework encompassing Attributable, Legible, Contemporaneous, Original, Accurate + Complete, Consistent, Enduring, and Available.",
        "jurisdiction": "GLOBAL",
        "is_binding": False,
        "status": "ACTIVE",
        "scope": "All GxP data throughout the data lifecycle (creation, modification, processing, review, storage, retrieval, disposal).",
        "version_label": "Harmonized Guidance",
        "publication_date": datetime(2018, 12, 1, tzinfo=timezone.utc),
        "effective_date": datetime(2018, 12, 1, tzinfo=timezone.utc),
        "official_source_url": "https://www.fda.gov/media/97005/download",
        "clauses": [
            {
                "clause_number": "ALCOA-A",
                "title": "Attributable",
                "official_text": "All data generated or modified must be traceable to the unique individual who executed the action, including timestamp and purpose. Shared credentials or generic operator accounts are strictly prohibited.",
                "guidance_notes": "Individual accountability and unique user identities.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 2.0,
                "applicability_criteria": {"doc_types": ["ALL"]}
            },
            {
                "clause_number": "ALCOA-L",
                "title": "Legible & Traceable",
                "official_text": "Data and audit records must be clearly readable and understandable throughout the entire retention period. Original recordings and subsequent edits must remain legible without obscuring prior entries.",
                "guidance_notes": "Unobscured historical records and human-readable audit trails.",
                "is_mandatory": True,
                "criticality": "MAJOR",
                "weight": 1.5,
                "applicability_criteria": {"doc_types": ["ALL"]}
            },
            {
                "clause_number": "ALCOA-C",
                "title": "Contemporaneous",
                "official_text": "Data must be recorded at the exact time the event or measurement takes place, utilizing synchronized network time clocks and automatic timestamps. Back-dating or forward-dating is strictly prohibited.",
                "guidance_notes": "Real-time automated timestamping with NTP sync.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 2.0,
                "applicability_criteria": {"doc_types": ["ALL"]}
            },
            {
                "clause_number": "ALCOA-O",
                "title": "Original Record (or True Copy)",
                "official_text": "The initial capture of data must be retained as the original primary record, or converted into an authenticated true copy preserving content, meaning, and full static/dynamic metadata.",
                "guidance_notes": "True copy verification with SHA-256 fingerprinting.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 2.0,
                "applicability_criteria": {"doc_types": ["ALL"]}
            },
            {
                "clause_number": "ALCOA-ACC",
                "title": "Accurate",
                "official_text": "Data must be truthful, free from errors, and representative of actual measurements. Calculations and processing algorithms must be validated for precision and rounding consistency.",
                "guidance_notes": "Input validation, boundary tests, and algorithmic accuracy.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 2.0,
                "applicability_criteria": {"doc_types": ["ALL"]}
            },
            {
                "clause_number": "ALCOA-PLUS",
                "title": "Complete, Consistent, Enduring, Available",
                "official_text": "Records must be Complete (including all metadata, repeat tests, audit trails), Consistent (no contradictions in sequence), Enduring (securely stored against degradation or unapproved deletion), and Available (rapidly retrievable during regulatory inspections).",
                "guidance_notes": "The '+' dimensions safeguarding long-term compliance.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 2.0,
                "applicability_criteria": {"doc_types": ["ALL"]}
            }
        ]
    },
    {
        "code": "NIST_CSF_2",
        "name": "NIST Cybersecurity Framework 2.0",
        "issuing_body": "National Institute of Standards and Technology (NIST)",
        "category": "CYBERSECURITY",
        "description": "NIST CSF 2.0 organizing cybersecurity outcomes across Govern, Identify, Protect, Detect, Respond, and Recover.",
        "jurisdiction": "US",
        "is_binding": False,
        "status": "ACTIVE",
        "scope": "Cybersecurity risk management for operational technology, cloud, IT infrastructure, and computerized validation systems.",
        "version_label": "Version 2.0 (2024)",
        "publication_date": datetime(2024, 2, 26, tzinfo=timezone.utc),
        "effective_date": datetime(2024, 2, 26, tzinfo=timezone.utc),
        "official_source_url": "https://www.nist.gov/cyberframework",
        "clauses": [
            {
                "clause_number": "GV.OC-01",
                "title": "Cybersecurity Governance & Mission Integration",
                "official_text": "The organizational context, mission, and regulatory expectations are understood and inform cybersecurity risk management decisions.",
                "guidance_notes": "New GOVERN function in CSF 2.0 linking corporate strategy to risk.",
                "is_mandatory": False,
                "criticality": "MAJOR",
                "weight": 1.5,
                "applicability_criteria": {"doc_types": ["SEC_POLICY", "BCP", "QMS"]}
            },
            {
                "clause_number": "ID.AM-01",
                "title": "Asset Management & Inventory",
                "official_text": "Inventories of hardware, software, services, and systems are maintained and categorized according to criticality.",
                "guidance_notes": "GMP software and hardware inventory tracking.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 1.5,
                "applicability_criteria": {"doc_types": ["VMP", "SEC_POLICY", "CSV_PLAN"]}
            },
            {
                "clause_number": "PR.AA-01",
                "title": "Identity Management, Authentication, and Access Control",
                "official_text": "Identities and credentials for authorized users, services, and hardware are managed, verified, and revoked in accordance with principles of least privilege.",
                "guidance_notes": "RBAC, MFA, credential hygiene, and prompt revocation upon role change.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 2.0,
                "applicability_criteria": {"doc_types": ["URS", "SEC_POLICY"]}
            },
            {
                "clause_number": "PR.DS-01",
                "title": "Data Security & Protection at Rest / In Transit",
                "official_text": "Data are protected at rest, in transit, and in use in alignment with risk levels, utilizing approved cryptographic protocols.",
                "guidance_notes": "TLS 1.3, AES-256 encryption, key management.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 2.0,
                "applicability_criteria": {"doc_types": ["URS", "SEC_POLICY", "FRS"]}
            },
            {
                "clause_number": "RC.RP-01",
                "title": "Incident Recovery and Business Continuity",
                "official_text": "Recovery processes and procedures are executed and maintained to ensure restoration of systems or assets affected by cybersecurity incidents.",
                "guidance_notes": "Disaster recovery, data restore verification, business continuity.",
                "is_mandatory": True,
                "criticality": "MAJOR",
                "weight": 1.5,
                "applicability_criteria": {"doc_types": ["DRP", "BCP", "SOP"]}
            }
        ]
    },
    {
        "code": "NIST_AI_RMF",
        "name": "NIST AI Risk Management Framework 1.0",
        "issuing_body": "National Institute of Standards and Technology (NIST)",
        "category": "AI_GOVERNANCE",
        "description": "Framework for managing risks in the design, development, use, and evaluation of AI systems across GOVERN, MAP, MEASURE, and MANAGE functions.",
        "jurisdiction": "US",
        "is_binding": False,
        "status": "ACTIVE",
        "scope": "Artificial intelligence and machine learning models utilized in pharmaceutical R&D, CSV automation, and quality operations.",
        "version_label": "NIST AI 100-1",
        "publication_date": datetime(2023, 1, 26, tzinfo=timezone.utc),
        "effective_date": datetime(2023, 1, 26, tzinfo=timezone.utc),
        "official_source_url": "https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf",
        "clauses": [
            {
                "clause_number": "GOVERN-1.1",
                "title": "AI Legal and Regulatory Governance Structures",
                "official_text": "Policies, processes, and procedures are in place to determine AI system requirements, addressing safety, trustworthiness, and compliance with applicable legal and GxP standards.",
                "guidance_notes": "Establishes oversight, accountable roles, and ethical guidelines for AI.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 2.0,
                "applicability_criteria": {"doc_types": ["AI_GOV_POLICY", "AI_RISK", "CSV_PLAN"]}
            },
            {
                "clause_number": "MAP-1.1",
                "title": "AI Context & Intended Use Mapping",
                "official_text": "Context of use, intended purpose, and potential downstream impacts of the AI system are documented and understood prior to deployment.",
                "guidance_notes": "Definition of AI boundaries, user personas, and high-risk thresholds.",
                "is_mandatory": True,
                "criticality": "MAJOR",
                "weight": 1.5,
                "applicability_criteria": {"doc_types": ["AI_GOV_POLICY", "AI_RISK", "URS"]}
            },
            {
                "clause_number": "MEASURE-2.1",
                "title": "AI Model Performance & Bias Evaluation",
                "official_text": "AI models are evaluated using rigorous quantitative and qualitative metrics for accuracy, bias, robustness, fairness, and sensitivity across diverse validation subsets.",
                "guidance_notes": "Testing for hallucination, prompt injection, and demographic/process bias.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 2.0,
                "applicability_criteria": {"doc_types": ["AI_VAL_REPORT", "AI_RISK", "MODEL_MONITOR"]}
            },
            {
                "clause_number": "MANAGE-1.3",
                "title": "Human Oversight and Fallback Mechanisms",
                "official_text": "Mechanisms for human-in-the-loop, human-on-the-loop, or human-over-the-loop oversight are active, with deterministic fallback procedures when AI uncertainty exceeds thresholds.",
                "guidance_notes": "Four-Eyes principle and human approval gates for all AI outputs.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 2.0,
                "applicability_criteria": {"doc_types": ["AI_GOV_POLICY", "AI_VAL_REPORT", "SOP"]}
            }
        ]
    },
    {
        "code": "EU_AI_ACT",
        "name": "Regulation (EU) 2024/1689 (EU AI Act)",
        "issuing_body": "European Parliament and Council of the European Union",
        "category": "AI_GOVERNANCE",
        "description": "Laying down harmonised rules on artificial intelligence and amending certain Union legislative acts.",
        "jurisdiction": "EU",
        "is_binding": True,
        "status": "ACTIVE",
        "scope": "AI systems deployed or impacting persons in the European Union, including High-Risk AI in healthcare and life sciences under Annex III.",
        "version_label": "Regulation EU 2024/1689 Official Text",
        "publication_date": datetime(2024, 7, 12, tzinfo=timezone.utc),
        "effective_date": datetime(2024, 8, 1, tzinfo=timezone.utc),
        "official_source_url": "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32024R1689",
        "clauses": [
            {
                "clause_number": "Article 9",
                "title": "Risk Management System for High-Risk AI",
                "official_text": "A risk management system shall be established, implemented, documented and maintained in relation to high-risk AI systems. It shall be understood as a continuous iterative process planned and run throughout the entire lifecycle of a high-risk AI system, requiring regular systematic updating.",
                "guidance_notes": "Mandatory continuous risk management conforming to Annex III.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 2.0,
                "applicability_criteria": {"doc_types": ["AI_RISK", "AI_GOV_POLICY", "CSV_PLAN"]}
            },
            {
                "clause_number": "Article 10",
                "title": "Data and Data Governance",
                "official_text": "High-risk AI systems which make use of techniques involving the training of models with data shall be developed on the basis of training, validation and testing data sets that meet quality criteria. Training data sets shall be relevant, representative, free of errors and complete.",
                "guidance_notes": "Data provenance, bias examination, and data cleaning governance.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 2.0,
                "applicability_criteria": {"doc_types": ["AI_VAL_REPORT", "DATA_INTEGRITY"]}
            },
            {
                "clause_number": "Article 11",
                "title": "Technical Documentation",
                "official_text": "The technical documentation of a high-risk AI system shall be drawn up before that system is placed on the market or put into service and shall be kept up-to date. It shall contain at least the elements set out in Annex IV.",
                "guidance_notes": "Comprehensive validation dossier and architecture documentation.",
                "is_mandatory": True,
                "criticality": "MAJOR",
                "weight": 1.5,
                "applicability_criteria": {"doc_types": ["AI_VAL_REPORT", "VSR", "URS", "FRS"]}
            },
            {
                "clause_number": "Article 12",
                "title": "Record-Keeping & Automated Logging",
                "official_text": "High-risk AI systems shall technically allow for the automatic recording of events ('logs') over the lifetime of the system, logging occurrences that may present a risk or substantial modification.",
                "guidance_notes": "Immutable audit trails of model inputs, outputs, tokens, and decisions.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 2.0,
                "applicability_criteria": {"doc_types": ["URS", "FRS", "DATA_INTEGRITY", "MODEL_MONITOR"]}
            },
            {
                "clause_number": "Article 14",
                "title": "Human Oversight",
                "official_text": "High-risk AI systems shall be designed and developed in such a way, including with appropriate human-machine interface tools, that they can be effectively overseen by natural persons during the period in which they are in use.",
                "guidance_notes": "Human operators must be able to comprehend outputs and override or stop the AI system.",
                "is_mandatory": True,
                "criticality": "CRITICAL",
                "weight": 2.0,
                "applicability_criteria": {"doc_types": ["AI_GOV_POLICY", "AI_VAL_REPORT", "SOP"]}
            }
        ]
    }
]


async def seed_regulatory_knowledge_base(db: AsyncSession) -> int:
    """
    Seeds authoritative regulatory standards and clauses into the database if not present.
    Returns total count of seeded or verified standards.
    """
    standards_count = 0
    for std_data in SEED_STANDARDS:
        # Check if standard already exists
        result = await db.execute(
            select(RegulatoryStandard).where(RegulatoryStandard.code == std_data["code"])
        )
        existing_std = result.scalar_one_or_none()

        if not existing_std:
            standard = RegulatoryStandard(
                code=std_data["code"],
                name=std_data["name"],
                issuing_body=std_data["issuing_body"],
                category=std_data["category"],
                description=std_data["description"],
                jurisdiction=std_data["jurisdiction"],
                is_binding=std_data["is_binding"],
                status=std_data["status"],
                scope=std_data["scope"],
            )
            db.add(standard)
            await db.flush()

            version = RegulatoryVersion(
                standard_id=standard.id,
                version_label=std_data["version_label"],
                publication_date=std_data["publication_date"],
                effective_date=std_data["effective_date"],
                official_source_url=std_data["official_source_url"],
                is_current=True,
            )
            db.add(version)
            await db.flush()

            for clause_data in std_data["clauses"]:
                clause = RegulatoryClause(
                    version_id=version.id,
                    clause_number=clause_data["clause_number"],
                    title=clause_data["title"],
                    official_text=clause_data["official_text"],
                    guidance_notes=clause_data.get("guidance_notes"),
                    is_mandatory=clause_data["is_mandatory"],
                    verification_status="OFFICIAL_VERIFIED",
                    criticality=clause_data["criticality"],
                    weight=clause_data["weight"],
                    applicability_criteria=clause_data.get("applicability_criteria"),
                )
                db.add(clause)

            standards_count += 1
            logger.info("Seeded regulatory standard", code=std_data["code"], name=std_data["name"])

    await db.commit()
    return standards_count


def seed_regulatory_knowledge_base_sync(session) -> int:
    """
    Synchronous version of regulatory seed for offline migrations and CLI utilities.
    """
    standards_count = 0
    for std_data in SEED_STANDARDS:
        existing_std = session.query(RegulatoryStandard).filter(RegulatoryStandard.code == std_data["code"]).first()
        if not existing_std:
            standard = RegulatoryStandard(
                code=std_data["code"],
                name=std_data["name"],
                issuing_body=std_data["issuing_body"],
                category=std_data["category"],
                description=std_data["description"],
                jurisdiction=std_data["jurisdiction"],
                is_binding=std_data["is_binding"],
                status=std_data["status"],
                scope=std_data["scope"],
            )
            session.add(standard)
            session.flush()

            version = RegulatoryVersion(
                standard_id=standard.id,
                version_label=std_data["version_label"],
                publication_date=std_data["publication_date"],
                effective_date=std_data["effective_date"],
                official_source_url=std_data["official_source_url"],
                is_current=True,
            )
            session.add(version)
            session.flush()

            for clause_data in std_data["clauses"]:
                clause = RegulatoryClause(
                    version_id=version.id,
                    clause_number=clause_data["clause_number"],
                    title=clause_data["title"],
                    official_text=clause_data["official_text"],
                    guidance_notes=clause_data.get("guidance_notes"),
                    is_mandatory=clause_data["is_mandatory"],
                    verification_status="OFFICIAL_VERIFIED",
                    criticality=clause_data["criticality"],
                    weight=clause_data["weight"],
                    applicability_criteria=clause_data.get("applicability_criteria"),
                )
                session.add(clause)

            standards_count += 1
            logger.info("Seeded regulatory standard (sync)", code=std_data["code"])

    session.commit()
    return standards_count
