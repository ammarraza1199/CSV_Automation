"""
Multi-Methodology Pharmaceutical Risk Engine.
Provides deterministic calculation formulas, schemas, and validators for 8 methodologies:
1. FMEA (Failure Mode and Effects Analysis)
2. 5x5 Risk Matrix
3. HAZOP (Hazard and Operability Study)
4. Fault Tree Analysis (FTA)
5. HACCP (Hazard Analysis Critical Control Point)
6. Bowtie Analysis
7. Cybersecurity Risk Assessment (NIST CSF 2.0)
8. AI Risk Assessment (NIST AI RMF 1.0)
"""
from __future__ import annotations

from typing import Any, Dict, List, Literal

MethodologyType = Literal[
    "fmea",
    "matrix_5x5",
    "hazop",
    "fta",
    "haccp",
    "bowtie",
    "cybersecurity_nist",
    "ai_risk_rmf",
]


def calculate_fmea_level(severity: int, occurrence: int, detectability: int) -> Dict[str, Any]:
    """
    Standard GxP FMEA formula:
    RPN = Severity * Occurrence * Detectability (1-125)
    """
    s = max(1, min(5, int(severity)))
    o = max(1, min(5, int(occurrence)))
    d = max(1, min(5, int(detectability)))
    rpn = s * o * d

    if rpn >= 50 or s == 5:
        level = "Critical"
    elif rpn >= 25 or s == 4:
        level = "High"
    elif rpn >= 10:
        level = "Medium"
    else:
        level = "Low"

    return {
        "severity": s,
        "occurrence": o,
        "detectability": d,
        "rpn": rpn,
        "risk_level": level,
        "normalized_level": level,
    }


def calculate_matrix_5x5_level(severity: int, likelihood: int) -> Dict[str, Any]:
    """
    5x5 Risk Heatmap Matrix calculation:
    Score = Severity (1-5) * Likelihood (1-5) (1-25)
    """
    s = max(1, min(5, int(severity)))
    l = max(1, min(5, int(likelihood)))
    score = s * l

    if score >= 20 or s == 5:
        level = "Critical"
    elif score >= 12:
        level = "High"
    elif score >= 6:
        level = "Medium"
    else:
        level = "Low"

    return {
        "severity": s,
        "likelihood": l,
        "score": score,
        "risk_level": level,
        "normalized_level": level,
    }


def calculate_hazop_level(consequence_severity: int, likelihood: int) -> Dict[str, Any]:
    """
    HAZOP Risk Ranking based on consequence severity and likelihood of safeguards failure.
    """
    s = max(1, min(5, int(consequence_severity)))
    l = max(1, min(5, int(likelihood)))
    score = s * l

    if score >= 18 or s == 5:
        level = "Critical"
    elif score >= 12:
        level = "High"
    elif score >= 6:
        level = "Medium"
    else:
        level = "Low"

    return {
        "consequence_severity": s,
        "likelihood": l,
        "hazop_score": score,
        "risk_level": level,
        "normalized_level": level,
    }


def calculate_fta_level(basic_event_probabilities: List[float], gate_type: str = "OR") -> Dict[str, Any]:
    """
    Fault Tree probability calculation:
    - AND gate: P(Top) = product(P_i)
    - OR gate: P(Top) = 1 - product(1 - P_i)
    """
    if not basic_event_probabilities:
        return {"top_probability": 0.0, "risk_level": "Low", "normalized_level": "Low"}

    gate = gate_type.upper()
    if gate == "AND":
        prob = 1.0
        for p in basic_event_probabilities:
            prob *= max(0.0, min(1.0, float(p)))
    else:  # OR gate
        q = 1.0
        for p in basic_event_probabilities:
            q *= (1.0 - max(0.0, min(1.0, float(p))))
        prob = 1.0 - q

    prob = round(prob, 4)
    if prob >= 0.10:
        level = "Critical"
    elif prob >= 0.03:
        level = "High"
    elif prob >= 0.005:
        level = "Medium"
    else:
        level = "Low"

    return {
        "gate_type": gate,
        "top_probability": prob,
        "risk_level": level,
        "normalized_level": level,
    }


def calculate_haccp_level(is_ccp: bool, severity: int = 3) -> Dict[str, Any]:
    """
    HACCP Critical Control Point risk determination.
    """
    if is_ccp:
        level = "Critical" if severity >= 4 else "High"
    else:
        level = "Medium" if severity >= 3 else "Low"

    return {
        "is_ccp": is_ccp,
        "risk_level": level,
        "normalized_level": level,
    }


def calculate_bowtie_level(
    threat_count: int,
    consequence_severity: int,
    preventive_barrier_count: int,
    mitigation_barrier_count: int,
) -> Dict[str, Any]:
    """
    Bowtie risk level evaluated by consequence severity versus barrier sufficiency.
    """
    s = max(1, min(5, int(consequence_severity)))
    total_barriers = max(1, preventive_barrier_count + mitigation_barrier_count)

    barrier_deficit = max(0, (s * 2) - total_barriers)

    if barrier_deficit >= 4 or (s == 5 and total_barriers < 3):
        level = "Critical"
    elif barrier_deficit >= 2:
        level = "High"
    elif barrier_deficit >= 1:
        level = "Medium"
    else:
        level = "Low"

    return {
        "consequence_severity": s,
        "barrier_count": total_barriers,
        "barrier_deficit": barrier_deficit,
        "risk_level": level,
        "normalized_level": level,
    }


def calculate_cybersecurity_level(impact_score: int, threat_likelihood: int) -> Dict[str, Any]:
    """
    NIST CSF 2.0 Cybersecurity risk scoring based on CIA impact and threat likelihood.
    """
    imp = max(1, min(5, int(impact_score)))
    like = max(1, min(5, int(threat_likelihood)))
    score = imp * like

    if score >= 20 or imp == 5:
        level = "Critical"
    elif score >= 12:
        level = "High"
    elif score >= 6:
        level = "Medium"
    else:
        level = "Low"

    return {
        "impact_score": imp,
        "threat_likelihood": like,
        "score": score,
        "risk_level": level,
        "normalized_level": level,
    }


def calculate_ai_risk_level(severity: int, autonomy_level: int, human_in_loop: bool) -> Dict[str, Any]:
    """
    NIST AI RMF 1.0 Risk scoring based on harm severity, model autonomy, and human oversight.
    """
    s = max(1, min(5, int(severity)))
    auto = max(1, min(5, int(autonomy_level)))

    score = s * auto
    if not human_in_loop:
        score += 5  # Penalty for unassisted autonomous decision making

    if score >= 20 or (s == 5 and not human_in_loop):
        level = "Critical"
    elif score >= 12:
        level = "High"
    elif score >= 7:
        level = "Medium"
    else:
        level = "Low"

    return {
        "harm_severity": s,
        "autonomy_level": auto,
        "human_in_loop": human_in_loop,
        "score": score,
        "risk_level": level,
        "normalized_level": level,
    }


def normalize_any_risk_level(methodology: str, payload: Dict[str, Any]) -> str:
    """
    Takes any methodology payload and deterministically normalizes it into
    one of: 'Low', 'Medium', 'High', 'Critical' for the unified risk register.
    """
    meth = str(methodology).lower()
    if meth == "fmea":
        s = payload.get("severity", 3)
        o = payload.get("occurrence", 3)
        d = payload.get("detectability", 3)
        return calculate_fmea_level(s, o, d)["normalized_level"]

    elif meth == "matrix_5x5":
        s = payload.get("severity", 3)
        l = payload.get("likelihood", 3)
        return calculate_matrix_5x5_level(s, l)["normalized_level"]

    elif meth == "hazop":
        s = payload.get("consequence_severity", payload.get("severity", 3))
        l = payload.get("likelihood", 3)
        return calculate_hazop_level(s, l)["normalized_level"]

    elif meth == "fta":
        probs = payload.get("basic_event_probabilities", [0.05])
        gate = payload.get("gate_type", "OR")
        return calculate_fta_level(probs, gate)["normalized_level"]

    elif meth == "haccp":
        is_ccp = bool(payload.get("is_ccp", False))
        s = payload.get("severity", 3)
        return calculate_haccp_level(is_ccp, s)["normalized_level"]

    elif meth == "bowtie":
        t_count = len(payload.get("threats", [1]))
        s = payload.get("consequence_severity", 3)
        p_count = len(payload.get("preventive_barriers", [1]))
        m_count = len(payload.get("recovery_barriers", [1]))
        return calculate_bowtie_level(t_count, s, p_count, m_count)["normalized_level"]

    elif meth == "cybersecurity_nist":
        imp = payload.get("impact_score", 3)
        like = payload.get("threat_likelihood", 3)
        return calculate_cybersecurity_level(imp, like)["normalized_level"]

    elif meth == "ai_risk_rmf":
        s = payload.get("harm_severity", payload.get("severity", 3))
        auto = payload.get("autonomy_level", 2)
        hil = payload.get("human_in_loop", True)
        return calculate_ai_risk_level(s, auto, hil)["normalized_level"]

    return "Medium"

