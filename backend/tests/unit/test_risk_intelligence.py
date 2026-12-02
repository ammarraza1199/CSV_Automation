"""
Unit tests for Multi-Methodology Pharmaceutical Risk Intelligence:
- Deterministic formulas for all 8 methodologies
- Cross-methodology normalization
- Methodology recommender
"""
import pytest
from app.services.risk_engine.methodologies import (
    calculate_fmea_level,
    calculate_matrix_5x5_level,
    calculate_hazop_level,
    calculate_fta_level,
    calculate_haccp_level,
    calculate_bowtie_level,
    calculate_cybersecurity_level,
    calculate_ai_risk_level,
    normalize_any_risk_level,
)
from app.services.risk_engine.recommender import rule_based_recommendation


def test_fmea_calculations():
    # Critical: S=5 or RPN >= 50
    res_crit = calculate_fmea_level(severity=5, occurrence=3, detectability=4)
    assert res_crit["risk_level"] == "Critical"
    assert res_crit["rpn"] == 60

    # Low: RPN < 10
    res_low = calculate_fmea_level(severity=2, occurrence=2, detectability=2)
    assert res_low["risk_level"] == "Low"
    assert res_low["rpn"] == 8


def test_matrix_5x5_calculations():
    # Critical: S=5 or Score >= 20
    res_crit = calculate_matrix_5x5_level(severity=4, likelihood=5)
    assert res_crit["risk_level"] == "Critical"
    assert res_crit["score"] == 20

    # High: 12 <= score < 20
    res_high = calculate_matrix_5x5_level(severity=3, likelihood=4)
    assert res_high["risk_level"] == "High"

    # Medium: 6 <= score < 12
    res_med = calculate_matrix_5x5_level(severity=2, likelihood=4)
    assert res_med["risk_level"] == "Medium"


def test_hazop_calculations():
    res = calculate_hazop_level(consequence_severity=4, likelihood=3)
    assert res["risk_level"] == "High"
    assert res["hazop_score"] == 12


def test_fta_calculations():
    # AND gate: product of probabilities
    res_and = calculate_fta_level(basic_event_probabilities=[0.1, 0.1], gate_type="AND")
    assert res_and["top_probability"] == 0.01

    # OR gate: 1 - product(1 - p)
    res_or = calculate_fta_level(basic_event_probabilities=[0.1, 0.05], gate_type="OR")
    assert res_or["top_probability"] == 0.145
    assert res_or["risk_level"] == "Critical"


def test_haccp_calculations():
    res_ccp = calculate_haccp_level(is_ccp=True, severity=4)
    assert res_ccp["risk_level"] == "Critical"

    res_non_ccp = calculate_haccp_level(is_ccp=False, severity=2)
    assert res_non_ccp["risk_level"] == "Low"


def test_bowtie_calculations():
    # Severe consequence with zero barriers -> Critical
    res = calculate_bowtie_level(
        threat_count=2,
        consequence_severity=5,
        preventive_barrier_count=1,
        mitigation_barrier_count=1,
    )
    assert res["risk_level"] == "Critical"


def test_cybersecurity_calculations():
    res = calculate_cybersecurity_level(impact_score=4, threat_likelihood=3)
    assert res["risk_level"] == "High"
    assert res["score"] == 12


def test_ai_risk_calculations():
    # Autonomous decision without human in the loop
    res_no_hil = calculate_ai_risk_level(severity=4, autonomy_level=4, human_in_loop=False)
    assert res_no_hil["risk_level"] == "Critical"

    # Low harm with human oversight
    res_hil = calculate_ai_risk_level(severity=2, autonomy_level=2, human_in_loop=True)
    assert res_hil["risk_level"] == "Low"


def test_normalize_any_risk_level():
    assert normalize_any_risk_level("fmea", {"severity": 5, "occurrence": 3, "detectability": 4}) == "Critical"
    assert normalize_any_risk_level("matrix_5x5", {"severity": 2, "likelihood": 2}) == "Low"
    assert normalize_any_risk_level("haccp", {"is_ccp": True, "severity": 4}) == "Critical"


def test_rule_based_recommendation():
    # AI system
    rec_ai = rule_based_recommendation("AI Chromatogram Predictor", "Model", 5, "Predicts peaks", has_ai_components=True)
    assert rec_ai["recommended_methodology"] == "ai_risk_rmf"

    # Continuous fluid processing
    rec_hazop = rule_based_recommendation("Bioreactor Fluid Harvest", "Automation", 4, "Controls buffer lines", is_continuous_process=True)
    assert rec_hazop["recommended_methodology"] == "hazop"

    # Cloud system
    rec_cloud = rule_based_recommendation("Enterprise Cloud QMS", "SaaS", 4, "Global document management")
    assert rec_cloud["recommended_methodology"] == "cybersecurity_nist"

    # GAMP Category 5 custom code
    rec_fmea = rule_based_recommendation("Custom Dispensing Engine", "Custom Code", 5, "Formula calculation")
    assert rec_fmea["recommended_methodology"] == "fmea"

