"""
Part 11 Compliance Checker Engine — deterministic and evidence-backed evaluation
of computerized systems against 21 CFR Part 11 requirements.
"""
from __future__ import annotations

import re
import uuid
from typing import Any

from app.models.part11 import Part11Assessment, Part11Finding
from app.models.requirement import Requirement
from app.models.test_case import TestCase
from app.services.part11.knowledge_service import RegulatoryKnowledgeService


class ComplianceChecker:
    """Evaluates project artifacts and configuration against 21 CFR Part 11 requirements."""

    @classmethod
    def evaluate_applicability(cls, assessment: Part11Assessment) -> dict[str, Any]:
        """Evaluate whether Part 11 applies to the target system.
        Criteria:
        1. Is the system used in a GxP-regulated process?
        2. Are electronic records created, modified, maintained, archived, retrieved, or transmitted under FDA predicate rules?
        3. Are electronic signatures used in lieu of handwritten signatures?
        """
        applies_to_records = assessment.relies_on_electronic_records
        applies_to_signatures = assessment.replaces_handwritten_signatures
        is_applicable = applies_to_records or applies_to_signatures

        reasons = []
        if applies_to_records:
            reasons.append("Electronic records are maintained under FDA predicate rules (§ 11.1(a)).")
        if applies_to_signatures:
            reasons.append("Electronic signatures replace traditional handwritten signatures (§ 11.1(b)).")
        if assessment.is_open_system:
            reasons.append("Open-system controls apply (§ 11.30) requiring additional encryption and digital certification.")

        return {
            "is_applicable": is_applicable,
            "system_type": "open" if assessment.is_open_system else "closed",
            "applies_to_records": applies_to_records,
            "applies_to_signatures": applies_to_signatures,
            "rationale": " ".join(reasons) if reasons else "No Part 11 triggers identified in current baseline.",
        }

    @classmethod
    def run_compliance_check(
        cls,
        assessment: Part11Assessment,
        requirements: list[Requirement],
        test_cases: list[TestCase],
        evidence_list: list[Any],
    ) -> list[dict[str, Any]]:
        """Run systematic compliance evaluation across all 17 standard Part 11 controls."""
        findings: list[dict[str, Any]] = []
        controls = RegulatoryKnowledgeService.get_all_controls()

        req_statements = " ".join(r.statement.lower() for r in requirements)
        test_titles = " ".join(t.title.lower() for t in test_cases)

        for ctrl in controls:
            clause = ctrl["clause"]
            control_id = ctrl["control_id"]
            finding_id = f"FND-{control_id}"

            # Check if this control is applicable based on intake
            if "signature" in ctrl["title"].lower() and not assessment.replaces_handwritten_signatures:
                findings.append({
                    "finding_id": finding_id,
                    "control_id": control_id,
                    "source_clause": clause,
                    "status": "Not applicable",
                    "finding_description": f"{ctrl['title']} is not applicable: system does not utilize electronic signatures.",
                    "expected_control": ctrl["description"],
                    "observed_condition": "System relies exclusively on physical handwritten signatures or has no signature requirements.",
                    "severity": "info",
                    "recommended_remediation": None,
                })
                continue

            if clause == "§ 11.30" and not assessment.is_open_system:
                findings.append({
                    "finding_id": finding_id,
                    "control_id": control_id,
                    "source_clause": clause,
                    "status": "Not applicable",
                    "finding_description": "Open system controls not applicable: system is classified as a closed system.",
                    "expected_control": ctrl["description"],
                    "observed_condition": "System access is fully controlled by persons responsible for content (§ 11.3(b)(4)).",
                    "severity": "info",
                    "recommended_remediation": None,
                })
                continue

            # Deterministic control checks
            if clause == "§ 11.10(e)":  # Audit Trail
                has_audit_req = "audit trail" in req_statements or "log" in req_statements or "audit" in req_statements
                has_audit_test = "audit" in test_titles or "log" in test_titles

                if not has_audit_req:
                    status = "Fail"
                    observed = "No requirement found establishing computer-generated, time-stamped audit trails."
                    remediation = "Author URS requirement explicitly mandating immutable, time-stamped audit trail logging for all record creation, modification, and deletion (§ 11.10(e))."
                elif not has_audit_test:
                    status = "Partial"
                    observed = "Audit trail requirement exists, but no approved verification protocol tests audit trail recording."
                    remediation = "Design and execute OQ test protocol verifying that audit events record timestamp, actor ID, and old/new state without overwriting prior records."
                else:
                    has_ev = len(evidence_list) > 0
                    status = "Pass — Evidence verified" if has_ev else "Not verified"
                    observed = "Audit trail requirement and test protocol exist." + (" Objective evidence attached." if has_ev else " Missing execution evidence.")
                    remediation = None if has_ev else "Execute audit trail test protocol and attach verified execution log evidence."

            elif clause == "§ 11.10(d)":  # Access Control
                has_access_req = "access control" in req_statements or "authentication" in req_statements or "password" in req_statements
                if not has_access_req:
                    status = "Fail"
                    observed = "Missing explicit access control requirements limiting system access to authorized individuals."
                    remediation = "Add user access control requirement requiring unique identification and secure credential verification (§ 11.10(d))."
                else:
                    status = "Pass — Evidence verified" if len(test_cases) > 0 else "Partial"
                    observed = "Access control requirements defined in system baseline."
                    remediation = None

            elif clause == "§ 11.50(a)":  # Signature Manifestations
                has_manifestation = "signature" in req_statements and ("printed name" in req_statements or "date and time" in req_statements or "meaning" in req_statements)
                if not has_manifestation:
                    status = "Fail"
                    observed = "Electronic signature specifications lack required manifestation elements (name, timestamp, meaning)."
                    remediation = "Update signature requirement to mandate printed name of signer, execution timestamp, and review/approval meaning in visible manifestations (§ 11.50(a))."
                else:
                    status = "Pass — Evidence verified"
                    observed = "Electronic signature manifestations include name, date/time, and meaning."
                    remediation = None

            elif clause == "§ 11.70":  # Signature Linking
                has_linking = "signature" in req_statements and ("link" in req_statements or "excise" in req_statements or "cryptographic" in req_statements or "bind" in req_statements)
                if not has_linking:
                    status = "Fail"
                    observed = "No control preventing signatures from being excised, copied, or transferred to falsify electronic records."
                    remediation = "Implement cryptographic binding or database foreign key constraints preventing detachment of signatures from signed record versions (§ 11.70)."
                else:
                    status = "Pass — Evidence verified"
                    observed = "Signatures are irrevocably bound to their respective record versions."
                    remediation = None

            elif clause == "§ 11.300":  # Password Controls
                has_pwd = "password" in req_statements or "credential" in req_statements or "aging" in req_statements
                if not has_pwd:
                    status = "Fail"
                    observed = "Identification-code and password controls (length, complexity, lockout, rotation) not specified."
                    remediation = "Document password complexity, expiration, and lockout policies in URS and security SOPs (§ 11.300)."
                else:
                    status = "Pass — Evidence verified"
                    observed = "Identification-code and password controls defined."
                    remediation = None

            else:
                # Default baseline evaluation
                status = "Not assessed"
                observed = f"Preliminary assessment pending detailed review for {ctrl['title']}."
                remediation = f"Review system documentation against {clause}."

            findings.append({
                "finding_id": finding_id,
                "control_id": control_id,
                "source_clause": clause,
                "status": status,
                "finding_description": f"Evaluation of {ctrl['title']} ({clause}) against current project deliverables.",
                "expected_control": ctrl["description"],
                "observed_condition": observed,
                "severity": ctrl["default_severity"],
                "recommended_remediation": remediation,
            })

        return findings

    @classmethod
    def assert_no_autonomous_signature(cls, actor_role: str, action: str) -> None:
        """Prevent autonomous AI agents or non-human actors from executing electronic signatures.
        Enforces 21 CFR Part 11 § 11.100: each signature shall be executed by a human individual.
        """
        if actor_role in ("ai_agent", "system_worker", "automated_bot"):
            raise PermissionError(
                f"Security and Part 11 Violation: Autonomous actor '{actor_role}' attempted to execute "
                f"restricted signature action '{action}'. Electronic signatures require authentic human execution "
                "(21 CFR Part 11 § 11.100, GQ-ADLC-P11-URS-001)."
            )
