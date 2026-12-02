"""
Part 11 Deliverables Generator — synthesizes the 12 regulatory deliverables
defined in GQ-ADLC-P11-URS-001 (P11-D01 through P11-D12).
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from app.models.part11 import Part11Assessment, Part11Deliverable, Part11Finding
from app.models.project import Project


DELIVERABLE_CATALOG = [
    ("P11-D01", "Part 11 Applicability Assessment"),
    ("P11-D02", "Part 11 Compliance Matrix"),
    ("P11-D03", "Part 11 User Requirements Specification (URS)"),
    ("P11-D04", "GxP / Part 11 Risk Assessment"),
    ("P11-D05", "Functional Requirements Specification (FRS)"),
    ("P11-D06", "Configuration / Design Assessment"),
    ("P11-D07", "Requirements Traceability Matrix (RTM)"),
    ("P11-D08", "Part 11 Test Protocol (IQ/OQ)"),
    ("P11-D09", "Test Execution and Evidence Report"),
    ("P11-D10", "Part 11 Gap Assessment & Findings"),
    ("P11-D11", "Deviation and Remediation Report"),
    ("P11-D12", "Part 11 Validation Summary Report (VSR)"),
]


class DeliverablesGenerator:
    """Compiles structured content for the 12 Part 11 CSV deliverables."""

    @classmethod
    def generate_all_deliverables(
        cls,
        project: Project,
        assessment: Part11Assessment,
        findings: list[Part11Finding],
        context_data: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Generate structured JSON manifests for all 12 deliverables."""
        deliverables = []
        now_iso = datetime.now(timezone.utc).isoformat()

        for code, title in DELIVERABLE_CATALOG:
            content = cls._compile_deliverable_content(
                code=code,
                title=title,
                project=project,
                assessment=assessment,
                findings=findings,
                context_data=context_data,
                timestamp=now_iso,
            )
            deliverables.append({
                "deliverable_code": code,
                "deliverable_title": title,
                "version": 1,
                "status": "draft",
                "content_json": content,
            })
        return deliverables

    @classmethod
    def _compile_deliverable_content(
        cls,
        code: str,
        title: str,
        project: Project,
        assessment: Part11Assessment,
        findings: list[Part11Finding],
        context_data: dict[str, Any],
        timestamp: str,
    ) -> dict[str, Any]:
        base_meta = {
            "deliverable_code": code,
            "title": title,
            "project_id": str(project.id),
            "project_name": project.name,
            "system_name": assessment.system_name,
            "system_version": assessment.system_version,
            "generated_at": timestamp,
            "regulatory_baseline": "21 CFR Part 11 & GAMP 5",
        }

        if code == "P11-D01":
            return {
                **base_meta,
                "applicability": {
                    "intended_use": assessment.intended_use,
                    "relies_on_electronic_records": assessment.relies_on_electronic_records,
                    "replaces_handwritten_signatures": assessment.replaces_handwritten_signatures,
                    "is_open_system": assessment.is_open_system,
                    "predicate_rules": assessment.applicable_predicate_rules or ["21 CFR Part 211", "21 CFR Part 820"],
                    "record_types": assessment.record_types or ["Batch Records", "Audit Logs", "Calibration Records"],
                    "verdict": "APPLICABLE" if (assessment.relies_on_electronic_records or assessment.replaces_handwritten_signatures) else "NOT APPLICABLE",
                },
            }

        elif code == "P11-D02":
            return {
                **base_meta,
                "matrix_entries": [
                    {
                        "clause": f.source_clause,
                        "control_id": f.control_id,
                        "status": f.status,
                        "finding": f.finding_description,
                        "remediation": f.recommended_remediation,
                    }
                    for f in findings
                ],
                "summary": {
                    "total_controls": len(findings),
                    "passed": sum(1 for f in findings if "pass" in f.status.lower()),
                    "failed": sum(1 for f in findings if f.status == "Fail"),
                    "partial": sum(1 for f in findings if f.status == "Partial"),
                },
            }

        elif code == "P11-D03":
            return {
                **base_meta,
                "requirements": [
                    {
                        "clause": f.source_clause,
                        "requirement_statement": f"The system shall comply with {f.source_clause}: {f.expected_control}",
                        "priority": "Mandatory",
                    }
                    for f in findings if f.status != "Not applicable"
                ],
            }

        elif code == "P11-D04":
            return {
                **base_meta,
                "risk_items": [
                    {
                        "risk_id": f"P11-RSK-{f.control_id}",
                        "clause": f.source_clause,
                        "failure_mode": f"Non-compliance with {f.source_clause}",
                        "impact": "Regulatory warning letter, 483 observation, or compromised data integrity",
                        "severity": f.severity,
                        "mitigation": f.expected_control,
                    }
                    for f in findings
                ],
            }

        elif code == "P11-D10":
            return {
                **base_meta,
                "gaps": [
                    {
                        "clause": f.source_clause,
                        "description": f.finding_description,
                        "observed_condition": f.observed_condition,
                        "severity": f.severity,
                        "remediation_action": f.recommended_remediation,
                    }
                    for f in findings if f.status in ("Fail", "Partial", "Not verified")
                ],
            }

        elif code == "P11-D12":
            return {
                **base_meta,
                "executive_summary": "Part 11 CSV Deliverables qualification synthesis.",
                "total_deliverables_compiled": 12,
                "status": "DRAFT_PENDING_QA_SIGN_OFF",
            }

        else:
            return {
                **base_meta,
                "deliverable_scope": f"Operational qualification documentation for {title}.",
                "data_items_count": len(findings),
            }
