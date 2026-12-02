"""
Compliance Finding to Risk Bridge.
Transforms document compliance gaps and unverified requirements directly into
actionable Risk items in any selected risk methodology.
"""
from __future__ import annotations

import uuid
from typing import Any, Dict

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.compliance import ComplianceFinding
from app.models.risk import Risk, RiskVersion
from app.models.traceability import TraceLink
from app.services.audit import record_event
from app.services.risk_engine.methodologies import normalize_any_risk_level


def build_methodology_payload_from_finding(
    methodology: str,
    finding: ComplianceFinding,
    clause_title: str,
    clause_number: str,
) -> Dict[str, Any]:
    """Generates an initial structured methodology payload from a compliance finding."""
    meth = str(methodology).lower()
    gap = finding.gap_description or finding.evaluation_notes
    remediation = finding.remediation_recommendation or "Implement verified operational and procedural controls."
    crit = finding.severity

    s_val = 5 if crit == "CRITICAL" else (4 if crit == "MAJOR" else 3)

    if meth == "fmea":
        return {
            "pre_scores": {"severity": s_val, "occurrence": 3, "detectability": 3},
            "post_scores": {"severity": s_val, "occurrence": 1, "detectability": 2},
            "methodology_data": {
                "system_component": "Regulatory & Procedural Controls",
                "failure_mode": f"Non-conformance with {clause_number}: {clause_title}",
                "effects_local": "Procedure or technical configuration deficiency",
                "effects_system": "Risk of regulatory audit observation or invalid records",
            }
        }

    elif meth == "matrix_5x5":
        return {
            "pre_scores": {"severity": s_val, "likelihood": 3},
            "post_scores": {"severity": s_val, "likelihood": 1},
            "methodology_data": {
                "matrix_category": "Compliance & Data Integrity",
                "severity_rationale": f"Direct regulatory expectation from {clause_number}",
                "likelihood_rationale": "Identified gap in current document baseline",
            }
        }

    elif meth == "hazop":
        return {
            "pre_scores": {"consequence_severity": s_val, "likelihood": 3},
            "post_scores": {"consequence_severity": s_val, "likelihood": 1},
            "methodology_data": {
                "node": "Validation Documentation & Lifecycle",
                "parameter": "Regulatory Procedural Control",
                "guide_word": "NO / NOT",
                "deviation": f"No adequate implementation of {clause_title}",
                "causes": gap,
                "consequences": "Regulatory citation and process vulnerability",
                "safeguards": remediation,
            }
        }

    elif meth == "fta":
        return {
            "pre_scores": {"basic_event_probabilities": [0.05, 0.03], "gate_type": "OR"},
            "post_scores": {"basic_event_probabilities": [0.005], "gate_type": "OR"},
            "methodology_data": {
                "top_event": f"Regulatory Non-Compliance with {clause_number}",
                "logic_gate": "OR",
                "basic_events": [
                    {"event_id": "BE-01", "name": f"Missing documentation for {clause_title}", "probability": 0.05},
                    {"event_id": "BE-02", "name": "Unverified operational verification", "probability": 0.03},
                ]
            }
        }

    elif meth == "haccp":
        return {
            "pre_scores": {"is_ccp": crit == "CRITICAL", "severity": s_val},
            "post_scores": {"is_ccp": False, "severity": s_val},
            "methodology_data": {
                "process_step": "Document Verification and Release",
                "hazard_type": "Data Integrity / Regulatory Non-compliance",
                "is_ccp": crit == "CRITICAL",
                "critical_limit": "100% compliance with authoritative requirement",
                "monitoring": "Four-Eyes QA review and audit trail verification",
                "corrective_actions": remediation,
            }
        }

    elif meth == "bowtie":
        return {
            "pre_scores": {"consequence_severity": s_val},
            "post_scores": {"consequence_severity": s_val},
            "methodology_data": {
                "central_hazard": f"Loss of Validated State: {clause_title}",
                "threats": ["Incomplete specification", "Unverified operational control"],
                "preventive_barriers": ["Formal procedural control", "Validation protocol verification"],
                "consequences": ["Audit observation (483/Warning Letter)", "Unreliable data records"],
                "recovery_barriers": ["CAPA execution", "SOP revision and retraining"],
            }
        }

    elif meth == "cybersecurity_nist":
        return {
            "pre_scores": {"impact_score": s_val, "threat_likelihood": 3},
            "post_scores": {"impact_score": s_val, "threat_likelihood": 1},
            "methodology_data": {
                "nist_function": "PROTECT" if "access" in clause_title.lower() or "security" in clause_title.lower() else "GOVERN",
                "asset": "Regulated Computerized System",
                "threat": "Unauthorized access, data tampering, or loss of auditability",
                "vulnerability": gap,
                "safeguards": remediation,
            }
        }

    elif meth == "ai_risk_rmf":
        return {
            "pre_scores": {"harm_severity": s_val, "autonomy_level": 3, "human_in_loop": True},
            "post_scores": {"harm_severity": s_val, "autonomy_level": 1, "human_in_loop": True},
            "methodology_data": {
                "rmf_function": "MANAGE" if "oversight" in clause_title.lower() else "MEASURE",
                "ai_risk_category": "Compliance Drift & Unverified Model Output",
                "harm_severity": s_val,
                "human_oversight": "Mandatory Four-Eyes review gate",
                "fallback_mechanism": "Deterministic manual workflow",
            }
        }

    # Fallback to FMEA
    return {
        "pre_scores": {"severity": s_val, "occurrence": 3, "detectability": 3},
        "post_scores": {"severity": s_val, "occurrence": 1, "detectability": 2},
        "methodology_data": {}
    }


async def convert_finding_to_risk(
    db: AsyncSession,
    finding_id: uuid.UUID,
    project_id: uuid.UUID,
    user_id: uuid.UUID,
    methodology: str = "fmea",
    assigned_to_id: uuid.UUID | None = None,
) -> Risk:
    """
    Executes conversion of a ComplianceFinding into a Risk item with full traceability.
    """
    # Fetch finding with clause
    stmt = (
        select(ComplianceFinding)
        .where(ComplianceFinding.id == finding_id)
    )
    result = await db.execute(stmt)
    finding = result.scalar_one_or_none()
    if not finding:
        raise ValueError("Compliance finding not found")

    # Fetch clause details
    from app.models.regulatory import RegulatoryClause
    clause = await db.get(RegulatoryClause, finding.clause_id)
    clause_title = clause.title if clause else "Regulatory Requirement"
    clause_num = clause.clause_number if clause else "REG-REQ"

    # Compute risk sequence number
    count_res = await db.execute(select(func.count(Risk.id)).where(Risk.project_id == project_id))
    risk_num = (count_res.scalar() or 0) + 1
    risk_id_code = f"RSK-{risk_num:03d}"

    # Build methodology payload
    payload = build_methodology_payload_from_finding(methodology, finding, clause_title, clause_num)
    pre_scores = payload["pre_scores"]
    post_scores = payload["post_scores"]
    methodology_data = payload["methodology_data"]

    normalized_level = normalize_any_risk_level(methodology, pre_scores)

    failure_mode = f"Non-conformance with {clause_num} ({clause_title})"
    cause = finding.gap_description or "Gap identified during automated regulatory compliance assessment."
    effect = "Potential compromise of validated state, data integrity, or regulatory inspection findings."
    proposed_controls = finding.remediation_recommendation or "Implement formal operational procedures and verification tests."

    risk = Risk(
        project_id=project_id,
        risk_id=risk_id_code,
        current_version=1,
        status="draft",
        methodology=methodology,
        methodology_data=methodology_data,
        normalized_risk_level=normalized_level,
        category="REGULATORY_GAP",
        source_finding_id=finding.id,
        failure_mode=failure_mode,
        cause=cause,
        effect=effect,
        impact_description=f"Impact on regulatory compliance with {clause_num}",
        current_controls="Preliminary document review",
        proposed_controls=proposed_controls,
        rationale=f"Converted from Document Intelligence finding on clause {clause_num}.",
        pre_mitigation_scores=pre_scores,
        post_mitigation_scores=post_scores,
        calculated_pre_risk_level=normalized_level,
        calculated_post_risk_level="Low",
        is_ai_generated=True,
    )
    db.add(risk)
    await db.flush()

    # Create initial version
    version = RiskVersion(
        risk_id=risk.id,
        version_number=1,
        status="draft",
        snapshot={
            "failure_mode": failure_mode,
            "methodology": methodology,
            "pre_scores": pre_scores,
            "level": normalized_level,
        },
        change_reason=f"Converted from compliance gap in {clause_num}",
        changed_by_id=user_id,
    )
    db.add(version)

    # Update finding with pointer
    finding.converted_to_risk_id = risk.id
    db.add(finding)

    # Establish bidirectional TraceLink
    trace_link = TraceLink(
        project_id=project_id,
        link_type="requirement_to_risk",
        status="confirmed",
        source_type="compliance_finding",
        source_id=finding.id,
        target_type="risk",
        target_id=risk.id,
        rationale=f"Compliance gap from {clause_num} converted to {methodology.upper()} risk {risk_id_code}.",
        is_ai_proposed=False,
        confirmed_by_id=user_id,
    )
    db.add(trace_link)

    # Record Audit Event
    await record_event(
        db,
        event_type="risk.created_from_finding",
        actor_id=user_id,
        project_id=project_id,
        artifact_type="risk",
        artifact_id=str(risk.id),
        artifact_version=1,
        description=f"Risk {risk_id_code} created from compliance gap {clause_num} using {methodology.upper()} methodology.",
    )

    await db.commit()
    await db.refresh(risk)
    return risk

