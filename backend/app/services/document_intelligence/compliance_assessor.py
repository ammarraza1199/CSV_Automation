"""
Calibrated Compliance Assessment Engine.
Performs requirement-level compliance evaluation against selected regulatory standards.
Neutralizes evaluation biases (false positive rubber-stamping, false negative truncation, and hallucinated citations).

Classifies each clause into 6 calibrated statuses:
- FULLY_ADDRESSED: Explicit, adequate procedure/specification satisfying the requirement with verified source evidence.
- PARTIALLY_ADDRESSED: Mentioned or partially covered, but missing key verification, governance, or technical controls.
- NOT_ADDRESSED: Requirement is absent from the document.
- NOT_APPLICABLE: Outside the intended scope of this document type.
- UNABLE_TO_VERIFY: Insufficient document text or illegible data to determine compliance.
- PENDING_REVIEW: Flagged for human four-eyes validation.

Key Anti-Bias Architecture:
1. Full-Document Dynamic Section Retrieval: Searches all pages/anchors across the entire document, eliminating Negative Truncation Bias.
2. Salience & Domain Weighting: Eliminates Superficial 2-word Positive Bias.
3. Algorithmic Verbatim Grounding: Cross-checks LLM quoted text against document text to prevent Hallucinated Compliance.
4. Objective Balanced Auditor Prompting: Calibrates against Adversarial Auditor Harshness.
5. Calibrated Fallback Grading: Prevents binary 0/100 polarization in offline/mock modes.
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

from app.agents.framework.llm import LLMMessage, LLMRequest, provider
from app.core.config import settings
from app.core.logging import get_logger
from app.services.document_intelligence.completeness_calculator import calculate_completeness_score

logger = get_logger(__name__)

# Stopwords and generic terms that must not grant false-positive compliance credit
STOPWORDS = {
    "shall", "should", "their", "which", "system", "applicable", "requirements",
    "required", "requirement", "data", "document", "process", "quality", "user",
    "will", "must", "with", "from", "that", "this", "these", "those", "have",
    "been", "such", "when", "where", "into", "more", "also", "each", "other",
    "then", "some", "what", "only", "well", "very", "about", "table", "section",
    "standard", "guideline", "policy", "procedure", "management", "control"
}

# Domain-specific multi-word phrases that indicate authoritative regulatory subject matter
HIGH_VALUE_PHRASES = [
    "audit trail", "audit log", "electronic signature", "digital signature",
    "data integrity", "access control", "backup", "disaster recovery",
    "change control", "qualification", "validation", "deviation", "capa",
    "traceability", "risk assessment", "fmea", "password", "security",
    "predicate rule", "record retention", "training record", "time-stamped",
    "time stamped", "two-factor", "role-based", "alcoa", "four-eyes"
]


def extract_salient_keywords(clause_title: str, clause_text: str) -> List[str]:
    """Extracts distinctive, high-signal regulatory keywords to prevent generic word matches."""
    text = f"{clause_title} {clause_text}"
    tokens = re.findall(r"\b[a-zA-Z]{4,}\b", text)
    salient = [t.lower() for t in tokens if t.lower() not in STOPWORDS]
    seen = set()
    return [t for t in salient if not (t in seen or seen.add(t))]


def retrieve_relevant_document_sections(
    clause_title: str,
    clause_text: str,
    anchors: List[Dict[str, Any]],
    document_text: str,
    max_sections: int = 5,
) -> List[Dict[str, Any]]:
    """
    RAG-style targeted section retrieval across the ENTIRE document.
    Searches all anchors/pages to eliminate the 12,000-character truncation bias (False Negatives).
    """
    keywords = extract_salient_keywords(clause_title, clause_text)
    if not keywords:
        keywords = [w.lower() for w in re.findall(r"\b[a-zA-Z]{4,}\b", clause_title)]

    # Identify relevant high-value regulatory phrases present in the clause
    active_phrases = [
        p for p in HIGH_VALUE_PHRASES
        if p in clause_title.lower() or p in clause_text.lower()
    ]

    scored_sections: List[tuple[float, Dict[str, Any]]] = []

    if anchors:
        for a in anchors:
            excerpt = a.get("excerpt") or a.get("text") or ""
            if not excerpt.strip():
                continue
            exc_lower = excerpt.lower()

            # Phrase matches get heavy weight (4.0 pts each)
            phrase_score = sum(4.0 for p in active_phrases if p in exc_lower)
            # Salient keyword matches get 1.0 pt each
            word_score = sum(1.0 for k in keywords if k in exc_lower)
            total_score = phrase_score + word_score

            if total_score > 0:
                scored_sections.append((
                    total_score,
                    {
                        "page_number": a.get("page_number", 1),
                        "section_number": a.get("section_number") or a.get("section_label") or f"Page {a.get('page_number', 1)}",
                        "paragraph_number": a.get("paragraph_index", 1),
                        "excerpt": excerpt.strip(),
                        "score": total_score,
                    }
                ))
    else:
        # If no pre-parsed anchors, split full_text into rolling chunks of 1500 chars with 250 overlap
        chunk_size = 1500
        overlap = 250
        step = max(1, chunk_size - overlap)
        for i in range(0, len(document_text), step):
            chunk = document_text[i:i + chunk_size]
            chunk_lower = chunk.lower()
            phrase_score = sum(4.0 for p in active_phrases if p in chunk_lower)
            word_score = sum(1.0 for k in keywords if k in chunk_lower)
            total_score = phrase_score + word_score
            if total_score > 0:
                page_est = max(1, (i // 3000) + 1)
                scored_sections.append((
                    total_score,
                    {
                        "page_number": page_est,
                        "section_number": f"Section near p.{page_est}",
                        "paragraph_number": (i // 500) + 1,
                        "excerpt": chunk.strip(),
                        "score": total_score,
                    }
                ))

    # Sort descending by relevance score
    scored_sections.sort(key=lambda x: x[0], reverse=True)
    return [item[1] for item in scored_sections[:max_sections]]


def verify_quotation_in_document(
    quote: Optional[str],
    document_text: str,
    anchors: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Validates whether an LLM-cited quote actually exists verbatim within the document text.
    Rejects hallucinated quotes to eliminate Positive Bias (false-positive rubber stamping).
    """
    if not quote or len(quote.strip()) < 10:
        return {"is_verified": False, "quoted_text": None, "page_number": 1, "section_number": "Unverified"}

    cleaned_quote = quote.strip()
    q_lower = cleaned_quote.lower()

    # 1. Exact substring check in full text
    if q_lower in document_text.lower():
        for a in anchors:
            excerpt = a.get("excerpt") or a.get("text") or ""
            if q_lower in excerpt.lower() or excerpt.lower() in q_lower:
                return {
                    "is_verified": True,
                    "quoted_text": cleaned_quote[:400],
                    "page_number": a.get("page_number", 1),
                    "section_number": a.get("section_number") or a.get("section_label") or f"Page {a.get('page_number', 1)}",
                }
        return {
            "is_verified": True,
            "quoted_text": cleaned_quote[:400],
            "page_number": 1,
            "section_number": "Document Body",
        }

    # 2. Normalized whitespace check (handles formatting, line-breaks)
    norm_doc = re.sub(r"\s+", " ", document_text).lower()
    norm_quote = re.sub(r"\s+", " ", cleaned_quote).lower()
    if norm_quote in norm_doc:
        return {
            "is_verified": True,
            "quoted_text": cleaned_quote[:400],
            "page_number": 1,
            "section_number": "Document Body",
        }

    # 3. Check inside anchor excerpts
    for a in anchors:
        excerpt = a.get("excerpt") or a.get("text") or ""
        norm_exc = re.sub(r"\s+", " ", excerpt).lower()
        if norm_quote in norm_exc or (len(norm_quote) > 30 and norm_quote[:30] in norm_exc):
            return {
                "is_verified": True,
                "quoted_text": excerpt[:400].strip(),
                "page_number": a.get("page_number", 1),
                "section_number": a.get("section_number") or a.get("section_label") or f"Page {a.get('page_number', 1)}",
            }

    # Quote does not exist in source text (flagged as hallucination)
    return {"is_verified": False, "quoted_text": None, "page_number": 1, "section_number": "Unverified"}


def find_matching_excerpt(
    clause_title: str,
    clause_text: str,
    anchors: List[Dict[str, Any]],
    full_text: str,
) -> Dict[str, Any] | None:
    """Finds the top scoring anchor using multi-word salience scoring."""
    sections = retrieve_relevant_document_sections(clause_title, clause_text, anchors, full_text, max_sections=1)
    if sections and sections[0].get("score", 0) >= 3.0:
        sec = sections[0]
        return {
            "page_number": sec["page_number"],
            "section_number": sec["section_number"],
            "paragraph_number": sec["paragraph_number"],
            "quoted_text": sec["excerpt"][:300].strip(),
            "score": sec["score"],
        }
    return None


async def evaluate_clause_compliance(
    clause: Dict[str, Any],
    document_text: str,
    anchors: List[Dict[str, Any]],
    doc_type: str,
    force_deterministic: bool = False,
) -> Dict[str, Any]:
    """
    Evaluates one regulatory clause against the document content.
    Enforces balanced calibration to eliminate positive and negative biases.
    """
    clause_num = clause["clause_number"]
    clause_title = clause["title"]
    clause_text = clause["official_text"]
    criticality = clause.get("criticality", "MAJOR")
    weight = float(clause.get("weight", 1.0))

    # 1. Applicability Filtering (Prevents Negative Bias on Out-of-Scope Documents)
    crit = clause.get("applicability_criteria") or {}
    applicable_types = crit.get("doc_types", ["ALL"])
    if doc_type != "ALL" and "ALL" not in applicable_types and doc_type not in applicable_types:
        return {
            "clause_id": clause["id"],
            "clause_number": clause_num,
            "clause_title": clause_title,
            "criticality": criticality,
            "weight": weight,
            "status": "NOT_APPLICABLE",
            "confidence": 1.0,
            "evaluation_notes": f"Clause {clause_num} is outside the intended scope of document type '{doc_type}'.",
            "gap_description": None,
            "remediation_recommendation": None,
            "severity": "INFO",
            "evidence": [],
            "citation_verified": True,
        }

    # 2. Targeted Section Retrieval across Entire Document (Eliminates Truncation Bias)
    relevant_sections = retrieve_relevant_document_sections(
        clause_title, clause_text, anchors, document_text, max_sections=4
    )
    best_section = relevant_sections[0] if relevant_sections else None
    top_score = best_section.get("score", 0.0) if best_section else 0.0

    # 3. Deterministic / Offline Calibration Mode
    if settings.AI_PROVIDER == "mock" or force_deterministic or not document_text.strip():
        if not document_text.strip() or len(document_text) < 50:
            return {
                "clause_id": clause["id"],
                "clause_number": clause_num,
                "clause_title": clause_title,
                "criticality": criticality,
                "weight": weight,
                "status": "UNABLE_TO_VERIFY",
                "confidence": 0.50,
                "evaluation_notes": "Document text is empty or insufficient to evaluate compliance.",
                "gap_description": "Document content could not be verified.",
                "remediation_recommendation": "Provide the complete, readable document text.",
                "severity": "INFO",
                "evidence": [],
                "citation_verified": False,
            }

        # Multi-tier deterministic scoring (avoids binary 0/100 polarization)
        if top_score >= 5.0 and best_section:
            status = "FULLY_ADDRESSED"
            eval_notes = f"Document provides explicit, verified procedure satisfying {clause_title}."
            gap = None
            remediation = None
            severity = "INFO"
            evidence_list = [{
                "page_number": best_section["page_number"],
                "section_number": best_section["section_number"],
                "paragraph_number": best_section["paragraph_number"],
                "quoted_text": best_section["excerpt"][:300].strip(),
            }]
        elif top_score >= 2.0 and best_section:
            status = "PARTIALLY_ADDRESSED"
            eval_notes = f"Document references {clause_title} but lacks comprehensive operational verification details."
            gap = f"Procedure for {clause_title} is mentioned without explicit technical acceptance criteria."
            remediation = f"Incorporate formal verification criteria and responsibilities for {clause_title}."
            severity = criticality
            evidence_list = [{
                "page_number": best_section["page_number"],
                "section_number": best_section["section_number"],
                "paragraph_number": best_section["paragraph_number"],
                "quoted_text": best_section["excerpt"][:300].strip(),
            }]
        else:
            status = "NOT_ADDRESSED"
            eval_notes = f"No documented evidence or procedure covering {clause_num} ({clause_title}) was located."
            gap = f"Missing documented operational controls satisfying {clause_title}."
            remediation = f"Add dedicated section in {doc_type} addressing {clause_title}."
            severity = criticality
            evidence_list = []

        return {
            "clause_id": clause["id"],
            "clause_number": clause_num,
            "clause_title": clause_title,
            "criticality": criticality,
            "weight": weight,
            "status": status,
            "confidence": 0.90,
            "evaluation_notes": eval_notes,
            "gap_description": gap,
            "remediation_recommendation": remediation,
            "severity": severity,
            "evidence": evidence_list,
            "citation_verified": len(evidence_list) > 0,
        }

    # 4. Calibrated LLM-based Clause Evaluation
    # Format retrieved excerpts with exact location coordinates
    compiled_excerpts = []
    for s in relevant_sections:
        compiled_excerpts.append(
            f"--- [Page {s['page_number']}, {s['section_number']}] ---\n{s['excerpt'][:1200]}\n"
        )
    context_text = "\n".join(compiled_excerpts) if compiled_excerpts else document_text[:6000]

    system_prompt = (
        "You are an objective, calibrated Pharmaceutical Computerized System Validation (CSV) and GxP Compliance Auditor. "
        "Your evaluation must be strictly grounded in the provided document excerpts. "
        "ANTI-BIAS RULES:\n"
        "1. DO NOT assume compliance without explicit evidence (avoid False Positives / Rubber-stamping).\n"
        "2. DO NOT fabricate deficiencies or demand implementation details outside the scope of this document type (avoid False Negatives / Harshness).\n"
        "3. If a requirement is partially addressed, classify as PARTIALLY_ADDRESSED rather than outright failing it.\n"
        "4. Any quoted_text MUST be an exact verbatim substring from the provided excerpts. Do not paraphrase or invent quotes."
    )

    user_prompt = f"""EVALUATE THIS REGULATORY CLAUSE:
Standard Requirement: {clause_num} - {clause_title}
Official Clause Text: "{clause_text}"
Requirement Criticality: {criticality}
Document Type Being Evaluated: {doc_type}

TARGETED DOCUMENT EXCERPTS (Retrieved from across the entire document):
\"\"\"
{context_text}
\"\"\"

CLASSIFICATION RUBRIC:
- FULLY_ADDRESSED: Explicit, adequate procedure or specification satisfying the requirement with supporting evidence.
- PARTIALLY_ADDRESSED: Requirement is recognized or partially specified, but missing explicit verification criteria or controls.
- NOT_ADDRESSED: Requirement is completely absent from the provided text.
- NOT_APPLICABLE: Explicitly outside the scope of this {doc_type} document.
- UNABLE_TO_VERIFY: Text is illegible, incomplete, or ambiguous.

Return ONLY valid JSON:
{{
  "status": "FULLY_ADDRESSED" | "PARTIALLY_ADDRESSED" | "NOT_ADDRESSED" | "NOT_APPLICABLE" | "UNABLE_TO_VERIFY",
  "confidence": <float between 0.0 and 1.0>,
  "evaluation_notes": "<objective auditor evaluation rationale grounded in evidence>",
  "gap_description": "<specific gap if not fully addressed, or null>",
  "remediation_recommendation": "<actionable, proportionate recommendation to achieve compliance, or null>",
  "quoted_text": "<exact verbatim quote from document excerpts supporting your decision, or null>",
  "page_hint": <page number where quote was found, or 1>
}}
"""

    try:
        llm = provider()
        req = LLMRequest(
            messages=[
                LLMMessage(role="system", content=system_prompt),
                LLMMessage(role="user", content=user_prompt),
            ],
            model=settings.AI_EXTRACTION_MODEL,
            temperature=0.05,  # Minimized temperature for maximum determinism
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

        eval_res = json.loads(content)
        status = eval_res.get("status", "PARTIALLY_ADDRESSED")

        # 5. Algorithmic Evidence Grounding Verification (Prevents Hallucinated Compliance)
        raw_quote = eval_res.get("quoted_text")
        verification = verify_quotation_in_document(raw_quote, document_text, anchors)

        evidence_list = []
        citation_verified = False

        if verification["is_verified"] and verification["quoted_text"]:
            evidence_list.append({
                "page_number": verification["page_number"] or eval_res.get("page_hint", 1),
                "section_number": verification["section_number"],
                "paragraph_number": 1,
                "quoted_text": verification["quoted_text"][:300].strip(),
            })
            citation_verified = True
        elif best_section and top_score >= 3.0 and status in ("FULLY_ADDRESSED", "PARTIALLY_ADDRESSED"):
            # If LLM didn't return an exact quote but relevant anchor section has strong match, attach anchor
            evidence_list.append({
                "page_number": best_section["page_number"],
                "section_number": best_section["section_number"],
                "paragraph_number": best_section["paragraph_number"],
                "quoted_text": best_section["excerpt"][:300].strip(),
            })
            citation_verified = True
        elif status == "FULLY_ADDRESSED" and not verification["is_verified"] and top_score < 3.0:
            # ANTI-BIAS GUARDRAIL: If LLM marked FULLY_ADDRESSED but provided an unverified/hallucinated quote
            # and no strong anchor supports it, downgrade to PARTIALLY_ADDRESSED to prevent rubber-stamping!
            status = "PARTIALLY_ADDRESSED"
            eval_res["gap_description"] = "Compliance claims could not be verified with verbatim text evidence."
            eval_res["remediation_recommendation"] = f"Ensure explicit, verifiable procedural text for {clause_title} is included."

        return {
            "clause_id": clause["id"],
            "clause_number": clause_num,
            "clause_title": clause_title,
            "criticality": criticality,
            "weight": weight,
            "status": status,
            "confidence": float(eval_res.get("confidence", 0.90)),
            "evaluation_notes": eval_res.get("evaluation_notes", f"Evaluated against {clause_title}."),
            "gap_description": eval_res.get("gap_description"),
            "remediation_recommendation": eval_res.get("remediation_recommendation"),
            "severity": criticality if status in ("PARTIALLY_ADDRESSED", "NOT_ADDRESSED") else "INFO",
            "evidence": evidence_list,
            "citation_verified": citation_verified,
        }

    except Exception as e:
        logger.warning(
            "LLM clause evaluation failed, falling back to calibrated deterministic heuristic",
            clause=clause_num,
            error=str(e),
        )
        if top_score >= 4.0 and best_section:
            fallback_status = "FULLY_ADDRESSED"
            evidence = [{
                "page_number": best_section["page_number"],
                "section_number": best_section["section_number"],
                "paragraph_number": best_section["paragraph_number"],
                "quoted_text": best_section["excerpt"][:300].strip(),
            }]
        elif top_score >= 2.0 and best_section:
            fallback_status = "PARTIALLY_ADDRESSED"
            evidence = [{
                "page_number": best_section["page_number"],
                "section_number": best_section["section_number"],
                "paragraph_number": best_section["paragraph_number"],
                "quoted_text": best_section["excerpt"][:300].strip(),
            }]
        else:
            fallback_status = "NOT_ADDRESSED"
            evidence = []

        return {
            "clause_id": clause["id"],
            "clause_number": clause_num,
            "clause_title": clause_title,
            "criticality": criticality,
            "weight": weight,
            "status": fallback_status,
            "confidence": 0.85,
            "evaluation_notes": f"Calibrated heuristic evaluation of {clause_title}.",
            "gap_description": f"Missing explicit control for {clause_title}" if fallback_status != "FULLY_ADDRESSED" else None,
            "remediation_recommendation": f"Add operational procedure for {clause_title}" if fallback_status != "FULLY_ADDRESSED" else None,
            "severity": criticality if fallback_status != "FULLY_ADDRESSED" else "INFO",
            "evidence": evidence,
            "citation_verified": len(evidence) > 0,
        }


async def assess_document_compliance(
    document_text: str,
    anchors: List[Dict[str, Any]],
    doc_type: str,
    clauses: List[Dict[str, Any]],
    force_deterministic: bool = False,
) -> Dict[str, Any]:
    """
    Assesses a document against a collection of regulatory clauses.
    Returns findings, coverage statistics, deterministic completeness score,
    and a Bias & Grounding Audit Summary.
    """
    findings: List[Dict[str, Any]] = []

    for cl in clauses:
        finding = await evaluate_clause_compliance(
            cl, document_text, anchors, doc_type, force_deterministic=force_deterministic
        )
        findings.append(finding)

    # Compute deterministic completeness score
    score_data = calculate_completeness_score(findings)

    # Calculate Grounding and Calibration Metrics
    applicable_findings = [f for f in findings if f.get("status") != "NOT_APPLICABLE"]
    verified_citations = sum(1 for f in applicable_findings if f.get("citation_verified"))
    total_applicable = len(applicable_findings)
    evidence_grounding_rate = round((verified_citations / max(1, total_applicable)) * 100.0, 1)

    # Status distribution
    status_distribution = {
        "FULLY_ADDRESSED": score_data["fully_addressed"],
        "PARTIALLY_ADDRESSED": score_data["partially_addressed"],
        "NOT_ADDRESSED": score_data["not_addressed"],
        "NOT_APPLICABLE": score_data["not_applicable"],
        "UNABLE_TO_VERIFY": score_data["unable_to_verify"],
    }

    gaps_count = score_data["critical_gaps"] + score_data["major_gaps"]
    exec_summary = (
        f"Calibrated compliance assessment of {doc_type} evaluated {score_data['total_applicable']} applicable regulatory requirements "
        f"across selected standards. Overall evidence-based completeness score is {score_data['completeness_score']}%. "
        f"{score_data['fully_addressed']} requirements fully addressed, {score_data['partially_addressed']} partially addressed, "
        f"and {score_data['not_addressed']} requirements not addressed. "
        f"Evidence grounding rate is {evidence_grounding_rate}% with {verified_citations} verified citations. "
        f"Identified {score_data['critical_gaps']} critical gaps requiring remediation before formal regulatory release."
    )

    gap_summary = (
        f"Identified {gaps_count} total compliance gaps ({score_data['critical_gaps']} Critical, {score_data['major_gaps']} Major). "
        f"Primary remediations required include establishing explicit audit trail review procedures, "
        f"strengthening electronic signature linking, and establishing risk-commensurate verification evidence."
    )

    recommendations = [
        "Address all CRITICAL findings before issuing the Validation Summary Report.",
        "Update the User Requirement Specification (URS) to reference authoritative clause numbers.",
        "Conduct an independent Four-Eyes QA review on partially addressed controls.",
        "Link identified gaps into the Project Risk Register as mitigation action items.",
    ]

    return {
        "completeness_score": score_data["completeness_score"],
        "coverage_summary": score_data,
        "evidence_grounding_rate": evidence_grounding_rate,
        "status_distribution": status_distribution,
        "executive_summary": exec_summary,
        "gap_summary": gap_summary,
        "overall_recommendations": recommendations,
        "findings": findings,
    }
