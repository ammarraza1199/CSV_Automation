"""
Unit tests for Document Compliance Intelligence:
- Deterministic completeness calculator
- Document classification heuristics
- Regulatory applicability rules
"""
import pytest
from app.services.document_intelligence.completeness_calculator import calculate_completeness_score
from app.services.document_intelligence.document_classifier import heuristic_classify
from app.services.document_intelligence.applicability_engine import recommend_applicable_standards
from app.services.document_intelligence.document_types import DOCUMENT_TYPES


def test_completeness_calculator_perfect_score():
    findings = [
        {"status": "FULLY_ADDRESSED", "weight": 2.0, "criticality": "CRITICAL"},
        {"status": "FULLY_ADDRESSED", "weight": 1.0, "criticality": "MAJOR"},
    ]
    res = calculate_completeness_score(findings)
    assert res["completeness_score"] == 100.0
    assert res["total_applicable"] == 2
    assert res["fully_addressed"] == 2
    assert res["critical_gaps"] == 0


def test_completeness_calculator_partial_and_excluded_na():
    findings = [
        {"status": "FULLY_ADDRESSED", "weight": 1.0, "criticality": "CRITICAL"},      # 1.0 * 1.0 = 1.0 pt
        {"status": "PARTIALLY_ADDRESSED", "weight": 1.0, "criticality": "MAJOR"},     # 1.0 * 0.5 = 0.5 pt
        {"status": "NOT_ADDRESSED", "weight": 1.0, "criticality": "CRITICAL"},        # 1.0 * 0.0 = 0.0 pt
        {"status": "NOT_APPLICABLE", "weight": 2.0, "criticality": "MINOR"},          # Excluded from denominator
    ]
    res = calculate_completeness_score(findings)
    # Total applicable weight = 3.0, weighted points = 1.5 -> (1.5 / 3.0) * 100 = 50.0%
    assert res["completeness_score"] == 50.0
    assert res["total_applicable"] == 3
    assert res["not_applicable"] == 1
    assert res["critical_gaps"] == 1  # 1 critical not addressed


def test_completeness_calculator_empty():
    res = calculate_completeness_score([])
    assert res["completeness_score"] == 0.0
    assert res["total_clauses"] == 0


def test_heuristic_document_classifier():
    # Test CSV Plan classification
    res_vp = heuristic_classify("Validation_Plan_LIMS_v2.0.pdf", "This Computer System Validation Plan defines...")
    assert res_vp["detected_doc_type"] == "CSV_PLAN"
    assert res_vp["detected_category"] == "CSV_VALIDATION"
    assert res_vp["confidence_score"] >= 0.75

    # Test URS classification
    res_urs = heuristic_classify("URS_Spectrometer.docx", "User Requirement Specification for chromatography")
    assert res_urs["detected_doc_type"] == "URS"
    assert res_urs["detected_category"] == "CSV_VALIDATION"

    # Test AI Governance Policy
    res_ai = heuristic_classify("AI_Ethics_Governance.pdf", "Corporate AI Governance Policy for machine learning")
    assert res_ai["detected_doc_type"] == "AI_GOV_POLICY"
    assert res_ai["detected_category"] == "SECURITY_AI"


def test_regulatory_applicability_recommendations():
    # URS should recommend GAMP 5, 21 CFR Part 11, EU Annex 11, ALCOA+
    recs = recommend_applicable_standards("URS", jurisdiction="GLOBAL", gamp_category=4)
    codes = [r["standard_code"] for r in recs]
    assert "GAMP_5_ED2" in codes
    assert "CFR_21_PART_11" in codes
    assert "ALCOA_PLUS" in codes

    # AI system should recommend NIST AI RMF and EU AI Act
    ai_recs = recommend_applicable_standards("AI_RISK", jurisdiction="GLOBAL", is_ai_system=True)
    ai_codes = [r["standard_code"] for r in ai_recs]
    assert "NIST_AI_RMF" in ai_codes
    assert "EU_AI_ACT" in ai_codes


def test_anti_bias_quote_verification():
    from app.services.document_intelligence.compliance_assessor import verify_quotation_in_document

    doc_text = "Section 4.2 Audit Trails: The application shall generate an automated computer-generated time-stamped audit trail for all GxP actions."
    anchors = [{"page_number": 4, "section_number": "4.2", "excerpt": doc_text}]

    # Verbatim quote should be verified
    res_valid = verify_quotation_in_document("automated computer-generated time-stamped audit trail", doc_text, anchors)
    assert res_valid["is_verified"] is True
    assert res_valid["page_number"] == 4

    # Hallucinated quote should be rejected
    res_fake = verify_quotation_in_document("The system uses quantum zero-knowledge proofs to seal records", doc_text, anchors)
    assert res_fake["is_verified"] is False
    assert res_fake["quoted_text"] is None


def test_anti_bias_full_document_section_retrieval():
    from app.services.document_intelligence.compliance_assessor import retrieve_relevant_document_sections

    # Create a document where the relevant section is on page 45 (deep in the document)
    anchors = [
        {"page_number": 1, "section_number": "1.0", "excerpt": "Table of Contents and General Introduction."},
        {"page_number": 2, "section_number": "2.0", "excerpt": "Scope of computerized system validation."},
        {"page_number": 45, "section_number": "11.5", "excerpt": "All electronic signatures must be linked to their respective electronic records securely."},
    ]

    sections = retrieve_relevant_document_sections(
        clause_title="Electronic Signature Linking",
        clause_text="Electronic signatures shall be linked to their respective electronic records.",
        anchors=anchors,
        document_text="",
        max_sections=1,
    )

    assert len(sections) == 1
    # Successfully retrieved from page 45, avoiding truncation bias
    assert sections[0]["page_number"] == 45
    assert "linked" in sections[0]["excerpt"]


