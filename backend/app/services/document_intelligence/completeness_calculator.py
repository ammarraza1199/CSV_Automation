"""
Deterministic Completeness Calculation Engine.
Calculates evidence-based document completeness percentages and coverage statistics.
This is a purely deterministic mathematical calculation — never hallucinated by AI.
"""
from __future__ import annotations

from typing import Any, Dict, List


def calculate_completeness_score(findings: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Computes deterministic compliance completeness score and breakdown from requirement findings.

    Scoring Logic:
    - FULLY_ADDRESSED: 1.0 factor
    - PARTIALLY_ADDRESSED: 0.5 factor
    - NOT_ADDRESSED: 0.0 factor
    - UNABLE_TO_VERIFY: 0.0 factor
    - PENDING_REVIEW: 0.0 factor
    - NOT_APPLICABLE: excluded from denominator

    Weighted Formula:
    Completeness % = (sum(Weight_i * Factor_i) / sum(Weight_i for all applicable)) * 100
    """
    if not findings:
        return {
            "completeness_score": 0.0,
            "raw_completeness_score": 0.0,
            "total_clauses": 0,
            "total_applicable": 0,
            "fully_addressed": 0,
            "partially_addressed": 0,
            "not_addressed": 0,
            "not_applicable": 0,
            "unable_to_verify": 0,
            "pending_review": 0,
            "critical_gaps": 0,
            "major_gaps": 0,
        }

    total_clauses = len(findings)
    fully_addressed = 0
    partially_addressed = 0
    not_addressed = 0
    not_applicable = 0
    unable_to_verify = 0
    pending_review = 0

    critical_gaps = 0
    major_gaps = 0

    weighted_points = 0.0
    total_applicable_weight = 0.0
    raw_points = 0.0
    total_applicable_count = 0

    for f in findings:
        status = str(f.get("status", "PENDING_REVIEW")).upper()
        weight = float(f.get("weight", 1.0))
        criticality = str(f.get("criticality", "MAJOR")).upper()

        if status == "FULLY_ADDRESSED":
            fully_addressed += 1
            total_applicable_count += 1
            raw_points += 1.0
            weighted_points += weight * 1.0
            total_applicable_weight += weight

        elif status == "PARTIALLY_ADDRESSED":
            partially_addressed += 1
            total_applicable_count += 1
            raw_points += 0.5
            weighted_points += weight * 0.5
            total_applicable_weight += weight
            if criticality == "CRITICAL":
                critical_gaps += 1
            elif criticality == "MAJOR":
                major_gaps += 1

        elif status == "NOT_ADDRESSED":
            not_addressed += 1
            total_applicable_count += 1
            total_applicable_weight += weight
            if criticality == "CRITICAL":
                critical_gaps += 1
            elif criticality == "MAJOR":
                major_gaps += 1

        elif status == "UNABLE_TO_VERIFY":
            unable_to_verify += 1
            total_applicable_count += 1
            total_applicable_weight += weight

        elif status == "NOT_APPLICABLE":
            not_applicable += 1
            # Excluded from denominator!

        else:  # PENDING_REVIEW or unknown
            pending_review += 1
            total_applicable_count += 1
            total_applicable_weight += weight

    if total_applicable_weight > 0:
        weighted_score = round((weighted_points / total_applicable_weight) * 100.0, 1)
    else:
        weighted_score = 100.0 if not_applicable > 0 else 0.0

    if total_applicable_count > 0:
        raw_score = round((raw_points / total_applicable_count) * 100.0, 1)
    else:
        raw_score = 100.0 if not_applicable > 0 else 0.0

    return {
        "completeness_score": weighted_score,
        "raw_completeness_score": raw_score,
        "total_clauses": total_clauses,
        "total_applicable": total_applicable_count,
        "fully_addressed": fully_addressed,
        "partially_addressed": partially_addressed,
        "not_addressed": not_addressed,
        "not_applicable": not_applicable,
        "unable_to_verify": unable_to_verify,
        "pending_review": pending_review,
        "critical_gaps": critical_gaps,
        "major_gaps": major_gaps,
    }

