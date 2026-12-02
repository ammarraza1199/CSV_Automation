"""
Risk Methodology Recommendation Engine.
Evaluates system context, GAMP classification, process type, and risk factors
to provide an explainable recommendation for the optimal risk assessment methodology.
"""
from __future__ import annotations

import json
from typing import Any, Dict, List

from app.agents.framework.llm import LLMMessage, LLMRequest, provider
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def rule_based_recommendation(
    system_name: str,
    system_type: str | None,
    gamp_category: int | None,
    intended_use: str | None,
    has_ai_components: bool = False,
    is_continuous_process: bool = False,
) -> Dict[str, Any]:
    """
    Deterministic rule-based recommendation based on GAMP 5 and ICH Q9(R1) principles.
    """
    desc = f"{system_name} {system_type or ''} {intended_use or ''}".lower()

    if has_ai_components or " ai" in desc or "llm" in desc or "machine learning" in desc:
        return {
            "recommended_methodology": "ai_risk_rmf",
            "secondary_methodologies": ["fmea", "cybersecurity_nist"],
            "rationale": (
                "The system incorporates AI/ML or generative capabilities. NIST AI RMF 1.0 "
                "provides specialized evaluation across GOVERN, MAP, MEASURE, and MANAGE functions, "
                "addressing hallucination, data drift, bias, and human oversight gates."
            ),
            "risk_factors": {
                "algorithmic_complexity": "High",
                "patient_safety_impact": "Direct/Indirect",
                "explainability_requirement": "Mandatory",
            }
        }

    if is_continuous_process or any(k in desc for k in ["bioreactor", "chromatography", "fermentation", "scada", "plc", "piping", "valve"]):
        return {
            "recommended_methodology": "hazop",
            "secondary_methodologies": ["fmea", "bowtie"],
            "rationale": (
                "The system governs automated, continuous fluid or physical processing. HAZOP (Hazard and Operability Study) "
                "is optimal for systematically identifying deviations from design intent using guide words (MORE, LESS, NO/NOT) "
                "on process nodes and parameters (flow, temperature, pressure)."
            ),
            "risk_factors": {
                "process_dynamics": "Continuous",
                "physical_consequences": "High",
                "safeguards_criticality": "Critical",
            }
        }

    if any(k in desc for k in ["cloud", "saas", "identity", "active directory", "api gateway", "network", "firewall"]):
        return {
            "recommended_methodology": "cybersecurity_nist",
            "secondary_methodologies": ["matrix_5x5", "fmea"],
            "rationale": (
                "The system represents cloud or networked IT infrastructure. NIST CSF 2.0 provides "
                "structured risk analysis across Govern, Identify, Protect, Detect, Respond, and Recover, "
                "evaluating threat vectors, vulnerabilities, and CIA triad impacts."
            ),
            "risk_factors": {
                "external_exposure": "High",
                "confidentiality_impact": "Critical",
                "data_integrity_impact": "High",
            }
        }

    if any(k in desc for k in ["contamination", "critical control point", "cleaning", "sterilization", "haccp"]):
        return {
            "recommended_methodology": "haccp",
            "secondary_methodologies": ["fmea", "hazop"],
            "rationale": (
                "The system directly manages microbiological, chemical, or physical contamination risks. "
                "HACCP is the international standard for defining Critical Control Points (CCPs), critical limits, "
                "and preventative monitoring in manufacturing processes."
            ),
            "risk_factors": {
                "contamination_risk": "Critical",
                "regulatory_enforcement": "High",
            }
        }

    if gamp_category == 5 or "custom" in desc or "bespoke" in desc:
        return {
            "recommended_methodology": "fmea",
            "secondary_methodologies": ["fta", "matrix_5x5"],
            "rationale": (
                "As a GAMP Category 5 custom computerized system, Failure Mode and Effects Analysis (FMEA) "
                "provides the rigorous quantitative scrutiny required by GAMP 5 Second Edition and ICH Q9(R1), "
                "calculating RPN based on Severity, Occurrence, and Detectability."
            ),
            "risk_factors": {
                "custom_code": "Yes",
                "verification_rigor": "High",
                "rpn_scoring": "Required",
            }
        }

    # Default to 5x5 Matrix or FMEA for standard configured systems
    return {
        "recommended_methodology": "matrix_5x5",
        "secondary_methodologies": ["fmea", "cybersecurity_nist"],
        "rationale": (
            "For standard configured or commercial systems (GAMP Category 3/4), a 5x5 Risk Heatmap Matrix "
            "offers an intuitive, highly visual balance between severity and likelihood, ensuring rapid, "
            "standardized risk prioritization without unnecessary computational overhead."
        ),
        "risk_factors": {
            "system_maturity": "Established Commercial",
            "configuration_scope": "Standard",
        }
    }


async def recommend_risk_methodology(
    system_name: str,
    system_type: str | None,
    gamp_category: int | None,
    intended_use: str | None,
    has_ai_components: bool = False,
    is_continuous_process: bool = False,
) -> Dict[str, Any]:
    """
    Produces an explainable risk methodology recommendation using LLM reasoning
    with robust rule-based fallback.
    """
    rule_res = rule_based_recommendation(
        system_name, system_type, gamp_category, intended_use, has_ai_components, is_continuous_process
    )

    if settings.AI_PROVIDER == "mock":
        return rule_res

    prompt = f"""You are a Principal Pharmaceutical Quality Risk Management (QRM) Consultant adhering to ICH Q9(R1) and GAMP 5 Second Edition.

SYSTEM DETAILS:
- System Name: {system_name}
- System Type: {system_type or 'Computerized System'}
- GAMP Category: Category {gamp_category or 4}
- Intended Use: {intended_use or 'Regulated GxP operation'}
- AI Components Present: {has_ai_components}
- Continuous Process: {is_continuous_process}

Available 8 Risk Methodologies:
1. fmea (Failure Mode and Effects Analysis - S*O*D RPN, component failures)
2. matrix_5x5 (5x5 Heatmap Matrix - Likelihood x Severity, commercial software)
3. hazop (Hazard and Operability Study - Guide words, continuous automation/fluidics)
4. fta (Fault Tree Analysis - Deductive logic gates AND/OR, catastrophic failure paths)
5. haccp (Hazard Analysis Critical Control Point - Process steps, CCPs, contamination)
6. bowtie (Bowtie Analysis - Clear threats, preventive barriers, consequences, recovery)
7. cybersecurity_nist (NIST CSF 2.0 - CIA triad, threats, asset vulnerabilities)
8. ai_risk_rmf (NIST AI RMF 1.0 - GOVERN, MAP, MEASURE, MANAGE, bias, drift, hallucination)

Recommend the optimal primary methodology and 2 secondary methodologies.
Explain the clear scientific rationale conforming to ICH Q9(R1).

Return ONLY JSON:
{{
  "recommended_methodology": "<one of the 8 codes>",
  "secondary_methodologies": ["<code 1>", "<code 2>"],
  "rationale": "<thorough explanation of why this methodology is optimal for this specific system>",
  "risk_factors": {{
    "factor_name": "high | medium | low"
  }}
}}
"""

    try:
        llm = provider()
        req = LLMRequest(
            messages=[
                LLMMessage(role="system", content="You are a pharmaceutical QRM expert. Return valid JSON only."),
                LLMMessage(role="user", content=prompt),
            ],
            model=settings.AI_EXTRACTION_MODEL,
            temperature=0.2,
            max_tokens=1024,
        )
        resp = await llm.complete(req)
        content = resp.content.strip()

        if content.startswith("```"):
            lines = content.split("\n")
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            content = "\n".join(lines).strip()

        parsed = json.loads(content)
        if parsed.get("recommended_methodology") in [
            "fmea", "matrix_5x5", "hazop", "fta", "haccp", "bowtie", "cybersecurity_nist", "ai_risk_rmf"
        ]:
            return parsed
        return rule_res

    except Exception as e:
        logger.warning("LLM methodology recommendation failed, using rule-based recommendation", error=str(e))
        return rule_res

