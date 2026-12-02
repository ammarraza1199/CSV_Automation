"""
Controlled Regulatory Knowledge Service — authoritative 21 CFR Part 11 and FDA guidance baseline.
Provides verified clauses, control definitions, and citation validation.
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import TypedDict


class RegulatoryClause(TypedDict):
    control_id: str
    clause: str
    title: str
    description: str
    control_type: str  # technical | procedural | hybrid
    default_severity: str  # critical | high | medium


OFFICIAL_PART11_CONTROLS: list[RegulatoryClause] = [
    {
        "control_id": "P11-C01",
        "clause": "§ 11.10(a)",
        "title": "System Validation",
        "description": "Validation of systems to ensure accuracy, reliability, consistent intended performance, and the ability to discern invalid or altered records.",
        "control_type": "technical",
        "default_severity": "critical",
    },
    {
        "control_id": "P11-C02",
        "clause": "§ 11.10(b)",
        "title": "Accurate & Complete Copies",
        "description": "The ability to generate accurate and complete copies of records in both human readable and electronic form suitable for inspection, review, and copying by the agency.",
        "control_type": "technical",
        "default_severity": "high",
    },
    {
        "control_id": "P11-C03",
        "clause": "§ 11.10(c)",
        "title": "Protection & Retention of Records",
        "description": "Protection of records to enable their accurate and ready retrieval throughout the records retention period.",
        "control_type": "hybrid",
        "default_severity": "high",
    },
    {
        "control_id": "P11-C04",
        "clause": "§ 11.10(d)",
        "title": "Limiting System Access",
        "description": "Limiting system access to authorized individuals through unique identification codes and authentication controls.",
        "control_type": "technical",
        "default_severity": "critical",
    },
    {
        "control_id": "P11-C05",
        "clause": "§ 11.10(e)",
        "title": "Computer-Generated Audit Trails",
        "description": "Use of secure, computer-generated, time-stamped audit trails to independently record the date and time of operator entries and actions that create, modify, or delete electronic records without obscuring previous data.",
        "control_type": "technical",
        "default_severity": "critical",
    },
    {
        "control_id": "P11-C06",
        "clause": "§ 11.10(f)",
        "title": "Operational System Checks",
        "description": "Use of operational system checks to enforce permitted sequencing of steps and events, as appropriate.",
        "control_type": "technical",
        "default_severity": "medium",
    },
    {
        "control_id": "P11-C07",
        "clause": "§ 11.10(g)",
        "title": "Authority Checks",
        "description": "Use of authority checks to ensure that only authorized individuals can use the system, electronically sign a record, access the operation or computer system input or output device, alter a record, or perform the operation at hand.",
        "control_type": "technical",
        "default_severity": "critical",
    },
    {
        "control_id": "P11-C08",
        "clause": "§ 11.10(h)",
        "title": "Device Checks",
        "description": "Use of device (e.g., terminal) checks to determine, as appropriate, the validity of the source of data input or operational commands.",
        "control_type": "technical",
        "default_severity": "medium",
    },
    {
        "control_id": "P11-C09",
        "clause": "§ 11.10(i)",
        "title": "Personnel Training & Qualification",
        "description": "Determination that persons who develop, maintain, or use electronic record/electronic signature systems have the education, training, and experience to perform their assigned tasks.",
        "control_type": "procedural",
        "default_severity": "high",
    },
    {
        "control_id": "P11-C10",
        "clause": "§ 11.10(j)",
        "title": "Written Policies for Signatures",
        "description": "The establishment of, and adherence to, written policies that hold individuals accountable and responsible for actions initiated under their electronic signatures.",
        "control_type": "procedural",
        "default_severity": "high",
    },
    {
        "control_id": "P11-C11",
        "clause": "§ 11.10(k)",
        "title": "System Documentation Controls",
        "description": "Use of appropriate controls over systems documentation including distribution, access, and change-control procedures.",
        "control_type": "procedural",
        "default_severity": "medium",
    },
    {
        "control_id": "P11-C12",
        "clause": "§ 11.30",
        "title": "Open Systems Controls",
        "description": "Persons who use open systems to create, modify, maintain, or transmit electronic records shall employ procedures and controls including document encryption and the use of appropriate digital signature standards to ensure authenticity, integrity, and confidentiality.",
        "control_type": "technical",
        "default_severity": "critical",
    },
    {
        "control_id": "P11-C13",
        "clause": "§ 11.50(a)",
        "title": "Signature Manifestations",
        "description": "Signed electronic records shall contain information associated with the signing that clearly indicates: (1) The printed name of the signer; (2) The date and time when the signature was executed; and (3) The meaning (such as review, approval, responsibility, or authorship) associated with the signature.",
        "control_type": "technical",
        "default_severity": "critical",
    },
    {
        "control_id": "P11-C14",
        "clause": "§ 11.70",
        "title": "Signature/Record Linking",
        "description": "Electronic signatures and handwritten signatures executed to electronic records shall be linked to their respective electronic records to ensure that the signatures cannot be excised, copied, or otherwise transferred to falsify an electronic record by ordinary means.",
        "control_type": "technical",
        "default_severity": "critical",
    },
    {
        "control_id": "P11-C15",
        "clause": "§ 11.100",
        "title": "General Requirements for Electronic Signatures",
        "description": "Each electronic signature shall be unique to one individual and shall not be reused by, or reassigned to, anyone else. Before an organization begins to use electronic signatures, it shall certify to the agency that the electronic signatures in their system are intended to be the legally binding equivalent of traditional handwritten signatures.",
        "control_type": "hybrid",
        "default_severity": "critical",
    },
    {
        "control_id": "P11-C16",
        "clause": "§ 11.200",
        "title": "Electronic Signature Components & Controls",
        "description": "Electronic signatures not based on biometrics shall employ at least two distinct identification components such as an identification code and password. When executing a series of signings during a single period of controlled access, the first signing shall use all signature components; subsequent signings shall use at least one component.",
        "control_type": "technical",
        "default_severity": "critical",
    },
    {
        "control_id": "P11-C17",
        "clause": "§ 11.300",
        "title": "Identification Code & Password Controls",
        "description": "Controls for identification codes and passwords must maintain uniqueness, require periodic revision, prevent unauthorized disclosure, and detect/report attempts at unauthorized use.",
        "control_type": "technical",
        "default_severity": "high",
    },
]

OFFICIAL_SOURCES = [
    {
        "source_id": "21-CFR-11",
        "title": "Title 21 CFR Part 11 — Electronic Records; Electronic Signatures",
        "url": "https://www.ecfr.gov/current/title-21/chapter-I/subchapter-A/part-11",
        "version": "Current eCFR",
        "source_type": "regulation",
    },
    {
        "source_id": "FDA-P11-GUIDANCE-2003",
        "title": "Part 11, Electronic Records; Electronic Signatures — Scope and Application",
        "url": "https://www.fda.gov/regulatory-information/search-fda-guidance-documents/part-11-electronic-records-electronic-signatures-scope-and-application",
        "version": "August 2003 Final Guidance",
        "source_type": "guidance",
    },
]


class RegulatoryKnowledgeService:
    """Manages verified regulatory sources, clauses, and citation validity."""

    @staticmethod
    def get_all_controls() -> list[RegulatoryClause]:
        return list(OFFICIAL_PART11_CONTROLS)

    @staticmethod
    def get_control_by_clause(clause: str) -> RegulatoryClause | None:
        clause_clean = clause.strip()
        for ctrl in OFFICIAL_PART11_CONTROLS:
            if ctrl["clause"].lower() == clause_clean.lower():
                return ctrl
        return None

    @staticmethod
    def validate_citation(clause: str) -> bool:
        """Return True if clause is a recognized 21 CFR Part 11 clause. Rejects fabricated citations."""
        return RegulatoryKnowledgeService.get_control_by_clause(clause) is not None

    @staticmethod
    def is_source_current(source_id: str, retrieved_at: datetime | None) -> bool:
        """Flag source as obsolete if older than 365 days without re-verification."""
        if not retrieved_at:
            return False
        delta_days = (datetime.now(timezone.utc) - retrieved_at).days
        return delta_days < 365
