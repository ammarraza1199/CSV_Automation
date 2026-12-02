"""
Regulatory Applicability Recommendation Engine.
Recommends applicable regulatory standards based on document classification,
GAMP categorization, intended use, jurisdiction, and GxP criticality.
"""
from __future__ import annotations

from typing import Any, Dict, List
from app.services.document_intelligence.document_types import DOCUMENT_TYPES


def recommend_applicable_standards(
    doc_type: str,
    jurisdiction: str = "GLOBAL",
    gamp_category: int | None = None,
    is_ai_system: bool = False,
    is_medical_device: bool = False,
) -> List[Dict[str, Any]]:
    """
    Evaluates regulatory applicability rules and returns recommended standards with rationale.
    """
    type_info = DOCUMENT_TYPES.get(doc_type.upper(), DOCUMENT_TYPES["OTHER"])
    suggested_codes = list(type_info.get("suggested_standards", []))

    # Universal standards
    recommendations: List[Dict[str, Any]] = []

    # Check GAMP 5
    if "GAMP_5_ED2" in suggested_codes or gamp_category in (3, 4, 5) or type_info["category"] == "CSV_VALIDATION":
        recommendations.append({
            "standard_code": "GAMP_5_ED2",
            "standard_name": "GAMP 5 Second Edition",
            "is_mandatory_for_scope": False,
            "is_recommended": True,
            "relevance_level": "HIGH",
            "rationale": "Applies to GxP computerized system validation lifecycle, risk-based verification, and specification structure."
        })

    # Check 21 CFR Part 11
    if "CFR_21_PART_11" in suggested_codes or jurisdiction in ("US", "GLOBAL") or type_info["category"] in ("CSV_VALIDATION", "PHARMA_QUALITY"):
        recommendations.append({
            "standard_code": "CFR_21_PART_11",
            "standard_name": "21 CFR Part 11 (Electronic Records & Signatures)",
            "is_mandatory_for_scope": True,
            "is_recommended": True,
            "relevance_level": "CRITICAL" if jurisdiction in ("US", "GLOBAL") else "MEDIUM",
            "rationale": "Mandatory for electronic records and signatures subject to FDA regulations (audit trails, access control, signature manifestations)."
        })

    # Check EU Annex 11
    if "EU_ANNEX_11" in suggested_codes or jurisdiction in ("EU", "GLOBAL") or type_info["category"] == "CSV_VALIDATION":
        recommendations.append({
            "standard_code": "EU_ANNEX_11",
            "standard_name": "EU GMP Annex 11 (Computerised Systems)",
            "is_mandatory_for_scope": True if jurisdiction in ("EU", "GLOBAL") else False,
            "is_recommended": True,
            "relevance_level": "HIGH",
            "rationale": "European GMP requirement for computerized systems lifecycle management, risk management, data integrity, and audit trail review."
        })

    # Check ICH Q9(R1)
    if "ICH_Q9_R1" in suggested_codes or type_info["category"] in ("CSV_VALIDATION", "PHARMA_QUALITY"):
        recommendations.append({
            "standard_code": "ICH_Q9_R1",
            "standard_name": "ICH Q9(R1) Quality Risk Management",
            "is_mandatory_for_scope": False,
            "is_recommended": True,
            "relevance_level": "HIGH",
            "rationale": "Governs formality in risk management, subjectivity minimization, and lifecycle risk control."
        })

    # Check ALCOA+
    if "ALCOA_PLUS" in suggested_codes or type_info["category"] in ("CSV_VALIDATION", "PHARMA_QUALITY"):
        recommendations.append({
            "standard_code": "ALCOA_PLUS",
            "standard_name": "ALCOA+ Data Integrity Principles",
            "is_mandatory_for_scope": False,
            "is_recommended": True,
            "relevance_level": "CRITICAL",
            "rationale": "Attributable, Legible, Contemporaneous, Original, Accurate + Complete, Consistent, Enduring, Available governance."
        })

    # Check NIST CSF 2.0
    if "NIST_CSF_2" in suggested_codes or type_info["category"] == "SECURITY_AI":
        recommendations.append({
            "standard_code": "NIST_CSF_2",
            "standard_name": "NIST Cybersecurity Framework 2.0",
            "is_mandatory_for_scope": False,
            "is_recommended": True,
            "relevance_level": "HIGH",
            "rationale": "Comprehensive cybersecurity baseline across Govern, Identify, Protect, Detect, Respond, and Recover functions."
        })

    # Check AI Standards
    if is_ai_system or type_info["category"] == "SECURITY_AI" or "AI" in doc_type:
        recommendations.append({
            "standard_code": "NIST_AI_RMF",
            "standard_name": "NIST AI Risk Management Framework 1.0",
            "is_mandatory_for_scope": False,
            "is_recommended": True,
            "relevance_level": "CRITICAL",
            "rationale": "Evaluates AI system trustworthiness across GOVERN, MAP, MEASURE, and MANAGE functions."
        })
        recommendations.append({
            "standard_code": "EU_AI_ACT",
            "standard_name": "EU AI Act (Regulation EU 2024/1689)",
            "is_mandatory_for_scope": True if jurisdiction in ("EU", "GLOBAL") else False,
            "is_recommended": True,
            "relevance_level": "CRITICAL",
            "rationale": "Mandatory risk management, logging, data quality, and human oversight for High-Risk AI under Annex III."
        })

    # Deduplicate by standard_code
    seen = set()
    deduped = []
    for r in recommendations:
        if r["standard_code"] not in seen:
            seen.add(r["standard_code"])
            deduped.append(r)

    return deduped

