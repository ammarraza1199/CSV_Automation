"""
Document Compliance Intelligence API Endpoints.
Handles:
- Central Regulatory Knowledge Base discovery & administration
- 35+ Document Type AI Classification with manual override
- Regulatory Applicability recommendations
- Asynchronous Requirement-level Compliance Assessment
- Finding details with exact citations and deterministic completeness scoring
- One-click Finding-to-Risk and Finding-to-Deviation conversion
"""
from __future__ import annotations

import uuid
from typing import Annotated, Any, Dict, List, Optional
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user_id
from app.core.logging import get_logger
from app.db.session import get_db

logger = get_logger(__name__)
from app.models.compliance import (
    ComplianceAssessment,
    ComplianceEvidence,
    ComplianceFinding,
    DocumentClassification,
)
from app.models.document import SourceDocument
from app.models.project import Project, ProjectMembership
from app.models.regulatory import RegulatoryClause, RegulatoryStandard, RegulatoryVersion
from app.models.deviation import Deviation
from app.services.audit import record_event
from app.services.document_intelligence.applicability_engine import recommend_applicable_standards
from app.services.document_intelligence.compliance_assessor import assess_document_compliance
from app.services.document_intelligence.document_classifier import classify_document_content
from app.services.document_intelligence.document_types import DOCUMENT_CATEGORIES, DOCUMENT_TYPES
from app.services.risk_engine.finding_bridge import convert_finding_to_risk

router = APIRouter(tags=["Document Intelligence"])


# Pydantic Schemas
class ClassificationUpdateRequest(BaseModel):
    confirmed_doc_type: str
    department: Optional[str] = None
    organization: Optional[str] = None
    process_name: Optional[str] = None
    intended_purpose: Optional[str] = None


class AssessmentTriggerRequest(BaseModel):
    standard_codes: List[str] = Field(default_factory=lambda: ["GAMP_5_ED2", "CFR_21_PART_11", "ICH_Q9_R1"])


class FindingOverrideRequest(BaseModel):
    user_override_status: str
    user_comment: Optional[str] = None


class ConvertToRiskRequest(BaseModel):
    methodology: str = "fmea"
    assigned_to_id: Optional[uuid.UUID] = None


class ConvertToDeviationRequest(BaseModel):
    title: Optional[str] = None
    impact_assessment: Optional[str] = None


async def _check_project_access(project_id: uuid.UUID, user, db: AsyncSession) -> Project:
    project = await db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if user.role == "administrator":
        return project
    res = await db.execute(
        select(ProjectMembership).where(
            ProjectMembership.project_id == project_id,
            ProjectMembership.user_id == user.id,
            ProjectMembership.is_active == True,
        )
    )
    if not res.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Access denied")
    return project


# --- Regulatory Knowledge Base Endpoints ---

@router.get("/regulatory/standards")
async def list_regulatory_standards(
    db: Annotated[AsyncSession, Depends(get_db)] = None,
    category: Optional[str] = Query(None),
):
    """Lists all version-controlled regulatory standards with active clause counts."""
    query = select(RegulatoryStandard)
    if category:
        query = query.where(RegulatoryStandard.category == category)
    result = await db.execute(query.order_by(RegulatoryStandard.code))
    standards = result.scalars().all()

    items = []
    for s in standards:
        # Get active version
        v_res = await db.execute(
            select(RegulatoryVersion).where(
                RegulatoryVersion.standard_id == s.id,
                RegulatoryVersion.is_current == True
            )
        )
        ver = v_res.scalar_one_or_none()
        clause_count = 0
        if ver:
            c_res = await db.execute(
                select(func.count(RegulatoryClause.id)).where(RegulatoryClause.version_id == ver.id)
            )
            clause_count = c_res.scalar() or 0

        items.append({
            "id": str(s.id),
            "code": s.code,
            "name": s.name,
            "issuing_body": s.issuing_body,
            "category": s.category,
            "description": s.description,
            "jurisdiction": s.jurisdiction,
            "is_binding": s.is_binding,
            "status": s.status,
            "current_version": ver.version_label if ver else "Initial",
            "clause_count": clause_count,
        })
    return {"items": items, "total": len(items)}


@router.get("/regulatory/standards/{code}/clauses")
async def get_standard_clauses(
    code: str,
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    """Retrieves all verified regulatory clauses for a specific standard."""
    s_res = await db.execute(select(RegulatoryStandard).where(RegulatoryStandard.code == code))
    std = s_res.scalar_one_or_none()
    if not std:
        raise HTTPException(status_code=404, detail="Regulatory standard not found")

    v_res = await db.execute(
        select(RegulatoryVersion).where(RegulatoryVersion.standard_id == std.id, RegulatoryVersion.is_current == True)
    )
    ver = v_res.scalar_one_or_none()
    if not ver:
        return {"standard": std.name, "clauses": []}

    c_res = await db.execute(
        select(RegulatoryClause).where(RegulatoryClause.version_id == ver.id).order_by(RegulatoryClause.clause_number)
    )
    clauses = c_res.scalars().all()

    return {
        "standard_code": std.code,
        "standard_name": std.name,
        "version": ver.version_label,
        "clauses": [
            {
                "id": str(c.id),
                "clause_number": c.clause_number,
                "title": c.title,
                "official_text": c.official_text,
                "guidance_notes": c.guidance_notes,
                "is_mandatory": c.is_mandatory,
                "criticality": c.criticality,
                "weight": c.weight,
                "applicability_criteria": c.applicability_criteria,
            }
            for c in clauses
        ],
    }


# --- Document Types Metadata ---

@router.get("/document-types")
async def list_supported_document_types():
    """Lists all 35+ supported document types grouped by category."""
    return {
        "categories": DOCUMENT_CATEGORIES,
        "document_types": list(DOCUMENT_TYPES.values()),
    }


# --- Project Document Intelligence Workflow ---

async def _get_document_text_and_anchors(
    doc: SourceDocument,
    db: AsyncSession,
) -> tuple[str, list[dict]]:
    """
    Safely retrieves the text content and anchors of a SourceDocument.
    1. Checks for anchors in the SourceAnchor database table.
    2. If not found or empty, attempts to download and parse the file from storage.
    3. Falls back to document title and original filename.
    """
    anchors: list[dict] = []
    text_content = ""

    # 1. Try querying SourceAnchor records from the database
    try:
        from app.models.document import SourceAnchor
        a_res = await db.execute(
            select(SourceAnchor)
            .where(SourceAnchor.document_id == doc.id)
            .order_by(SourceAnchor.page_number, SourceAnchor.paragraph_index)
        )
        anchor_rows = a_res.scalars().all()
        if anchor_rows:
            anchors = [
                {
                    "page_number": a.page_number or 1,
                    "section_number": a.section_label,
                    "paragraph_index": a.paragraph_index,
                    "excerpt": a.excerpt or "",
                }
                for a in anchor_rows
            ]
            text_content = "\n\n".join(a.excerpt for a in anchor_rows if a.excerpt)
    except Exception as exc:
        logger.warning(f"Failed to query anchors from database: {exc}")

    # 2. If no text from anchors, try downloading from storage
    if not text_content.strip() and getattr(doc, "storage_key", None):
        try:
            from app.services.storage import get_storage
            from app.services.document_parser import parse_document
            storage = get_storage()
            data = await storage.download(doc.storage_key)
            parsed = parse_document(data, doc.file_extension)
            text_content = parsed.get("text", "")
            if not anchors and parsed.get("anchors"):
                anchors = [
                    {
                        "page_number": a.get("page_number", 1),
                        "section_number": a.get("section_label"),
                        "paragraph_index": a.get("paragraph_index"),
                        "excerpt": a.get("excerpt", ""),
                    }
                    for a in parsed["anchors"]
                ]
        except Exception as exc:
            logger.warning(f"Failed to download or parse document from storage: {exc}")

    # 3. Fallback to document title / original filename
    if not text_content.strip():
        text_content = getattr(doc, "document_title", None) or getattr(doc, "original_filename", "") or ""

    return text_content, anchors


@router.post("/projects/{project_id}/documents/{document_id}/classify")
async def classify_project_document(
    project_id: uuid.UUID,
    document_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    """
    Triggers AI-powered classification for an ingested document.
    Categorizes into one of 35+ types with confidence score and extracted metadata.
    """
    await _check_project_access(project_id, user, db)
    doc = await db.get(SourceDocument, document_id)
    if not doc or doc.project_id != project_id:
        raise HTTPException(status_code=404, detail="Document not found")

    # Check if existing classification exists
    c_res = await db.execute(
        select(DocumentClassification).where(
            DocumentClassification.document_id == document_id,
            DocumentClassification.project_id == project_id,
        )
    )
    existing = c_res.scalar_one_or_none()
    if existing:
        return {
            "id": str(existing.id),
            "detected_category": existing.detected_category,
            "detected_doc_type": existing.detected_doc_type,
            "confirmed_doc_type": existing.confirmed_doc_type,
            "confidence_score": existing.confidence_score,
            "extracted_metadata": {
                "doc_id": existing.extracted_doc_id,
                "version": existing.extracted_version,
                "department": existing.department,
                "organization": existing.organization,
                "process_name": existing.process_name,
                "intended_purpose": existing.intended_purpose,
                "main_sections": existing.main_sections,
                "referenced_standards": existing.referenced_standards,
                "key_topics": existing.key_topics,
            },
            "classification_rationale": existing.classification_rationale,
        }

    # Run AI classifier
    text_content, _ = await _get_document_text_and_anchors(doc, db)
    classification_data = await classify_document_content(doc.original_filename, text_content)

    new_class = DocumentClassification(
        document_id=document_id,
        project_id=project_id,
        detected_category=classification_data["detected_category"],
        detected_doc_type=classification_data["detected_doc_type"],
        confirmed_doc_type=classification_data["confirmed_doc_type"],
        confidence_score=classification_data["confidence_score"],
        extracted_doc_id=classification_data.get("extracted_doc_id"),
        extracted_version=classification_data.get("extracted_version"),
        department=classification_data.get("department"),
        organization=classification_data.get("organization"),
        process_name=classification_data.get("process_name"),
        intended_purpose=classification_data.get("intended_purpose"),
        main_sections=classification_data.get("main_sections"),
        referenced_standards=classification_data.get("referenced_standards"),
        key_topics=classification_data.get("key_topics"),
        classification_rationale=classification_data.get("classification_rationale"),
    )
    db.add(new_class)
    await record_event(
        db,
        event_type="document.classified",
        actor_id=user.id,
        project_id=project_id,
        artifact_type="document",
        artifact_id=str(document_id),
        description=f"Document classified as '{new_class.confirmed_doc_type}' ({new_class.confidence_score * 100:.0f}% confidence)",
    )
    await db.commit()
    await db.refresh(new_class)

    return {
        "id": str(new_class.id),
        "detected_category": new_class.detected_category,
        "detected_doc_type": new_class.detected_doc_type,
        "confirmed_doc_type": new_class.confirmed_doc_type,
        "confidence_score": new_class.confidence_score,
        "extracted_metadata": {
            "doc_id": new_class.extracted_doc_id,
            "version": new_class.extracted_version,
            "department": new_class.department,
            "organization": new_class.organization,
            "process_name": new_class.process_name,
            "intended_purpose": new_class.intended_purpose,
            "main_sections": new_class.main_sections,
            "referenced_standards": new_class.referenced_standards,
            "key_topics": new_class.key_topics,
        },
        "classification_rationale": new_class.classification_rationale,
    }


@router.patch("/projects/{project_id}/documents/{document_id}/classification")
async def update_document_classification(
    project_id: uuid.UUID,
    document_id: uuid.UUID,
    body: ClassificationUpdateRequest,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    """Allows manual user confirmation or correction of the detected document type and metadata."""
    await _check_project_access(project_id, user, db)
    c_res = await db.execute(
        select(DocumentClassification).where(
            DocumentClassification.document_id == document_id,
            DocumentClassification.project_id == project_id,
        )
    )
    classification = c_res.scalar_one_or_none()
    if not classification:
        raise HTTPException(status_code=404, detail="Document classification not found")

    old_type = classification.confirmed_doc_type
    classification.confirmed_doc_type = body.confirmed_doc_type
    if body.department is not None:
        classification.department = body.department
    if body.organization is not None:
        classification.organization = body.organization
    if body.process_name is not None:
        classification.process_name = body.process_name
    if body.intended_purpose is not None:
        classification.intended_purpose = body.intended_purpose

    # Update category if type changed
    if body.confirmed_doc_type in DOCUMENT_TYPES:
        classification.detected_category = DOCUMENT_TYPES[body.confirmed_doc_type]["category"]

    await record_event(
        db,
        event_type="document.classification_corrected",
        actor_id=user.id,
        project_id=project_id,
        artifact_type="document",
        artifact_id=str(document_id),
        description=f"User corrected document type from '{old_type}' to '{body.confirmed_doc_type}'",
    )
    await db.commit()
    await db.refresh(classification)

    return {
        "status": "success",
        "confirmed_doc_type": classification.confirmed_doc_type,
        "detected_category": classification.detected_category,
    }


@router.get("/projects/{project_id}/documents/{document_id}/applicable-standards")
async def get_applicable_standards(
    project_id: uuid.UUID,
    document_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    """Returns AI-recommended regulatory standards based on document classification and project scope."""
    project = await _check_project_access(project_id, user, db)
    c_res = await db.execute(
        select(DocumentClassification).where(
            DocumentClassification.document_id == document_id,
            DocumentClassification.project_id == project_id,
        )
    )
    classification = c_res.scalar_one_or_none()
    doc_type = classification.confirmed_doc_type if classification else "OTHER"

    recs = recommend_applicable_standards(
        doc_type=doc_type,
        jurisdiction="GLOBAL",
        gamp_category=getattr(project, "gamp_category", 4),
        is_ai_system=bool(getattr(project, "ai_governance_tier", None)),
    )
    return {"recommended_standards": recs}


@router.post("/projects/{project_id}/documents/{document_id}/assess")
async def run_compliance_assessment(
    project_id: uuid.UUID,
    document_id: uuid.UUID,
    body: AssessmentTriggerRequest,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    """
    Executes requirement-level compliance assessment against selected standards.
    Computes exact deterministic completeness percentage and extracts page-level citations.
    """
    await _check_project_access(project_id, user, db)
    doc = await db.get(SourceDocument, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    c_res = await db.execute(
        select(DocumentClassification).where(
            DocumentClassification.document_id == document_id,
            DocumentClassification.project_id == project_id,
        )
    )
    classification = c_res.scalar_one_or_none()
    doc_type = classification.confirmed_doc_type if classification else "OTHER"

    # Fetch all clauses for requested standards
    all_clauses = []
    for code in body.standard_codes:
        s_res = await db.execute(select(RegulatoryStandard).where(RegulatoryStandard.code == code))
        std = s_res.scalar_one_or_none()
        if not std:
            continue
        v_res = await db.execute(
            select(RegulatoryVersion).where(RegulatoryVersion.standard_id == std.id, RegulatoryVersion.is_current == True)
        )
        ver = v_res.scalar_one_or_none()
        if not ver:
            continue
        c_res = await db.execute(select(RegulatoryClause).where(RegulatoryClause.version_id == ver.id))
        clauses = c_res.scalars().all()
        for c in clauses:
            all_clauses.append({
                "id": c.id,
                "clause_number": c.clause_number,
                "title": c.title,
                "official_text": c.official_text,
                "criticality": c.criticality,
                "weight": c.weight,
                "applicability_criteria": c.applicability_criteria,
            })

    if not all_clauses:
        raise HTTPException(status_code=400, detail="No regulatory clauses found for selected standards.")

    # Ingest document text and anchors
    document_text, anchors = await _get_document_text_and_anchors(doc, db)

    # Run Assessment Engine
    assessment_res = await assess_document_compliance(
        document_text=document_text,
        anchors=anchors,
        doc_type=doc_type,
        clauses=all_clauses,
    )

    # Persist ComplianceAssessment record
    assessment = ComplianceAssessment(
        project_id=project_id,
        document_id=document_id,
        assessment_version=1,
        status="COMPLETED",
        applied_standards=body.standard_codes,
        completeness_score=assessment_res["completeness_score"],
        coverage_summary=assessment_res["coverage_summary"],
        executive_summary=assessment_res["executive_summary"],
        gap_summary=assessment_res["gap_summary"],
        overall_recommendations=assessment_res["overall_recommendations"],
        assessed_by_id=user.id,
    )
    db.add(assessment)
    await db.flush()

    # Persist findings and evidence
    for f in assessment_res["findings"]:
        finding = ComplianceFinding(
            assessment_id=assessment.id,
            clause_id=f["clause_id"],
            status=f["status"],
            confidence=f["confidence"],
            evaluation_notes=f["evaluation_notes"],
            gap_description=f.get("gap_description"),
            remediation_recommendation=f.get("remediation_recommendation"),
            severity=f.get("severity", "MAJOR"),
            is_accepted=False,
        )
        db.add(finding)
        await db.flush()

        for ev in f.get("evidence", []):
            evidence = ComplianceEvidence(
                finding_id=finding.id,
                page_number=ev.get("page_number", 1),
                section_number=ev.get("section_number"),
                paragraph_number=ev.get("paragraph_number", 1),
                quoted_text=ev.get("quoted_text", ""),
            )
            db.add(evidence)

    await record_event(
        db,
        event_type="assessment.completed",
        actor_id=user.id,
        project_id=project_id,
        artifact_type="compliance_assessment",
        artifact_id=str(assessment.id),
        description=f"Compliance assessment completed: {assessment.completeness_score:.1f}% completeness across {len(body.standard_codes)} standards.",
    )
    await db.commit()
    await db.refresh(assessment)

    return {
        "assessment_id": str(assessment.id),
        "status": assessment.status,
        "completeness_score": assessment.completeness_score,
        "coverage_summary": assessment.coverage_summary,
        "executive_summary": assessment.executive_summary,
        "gap_summary": assessment.gap_summary,
        "recommendations": assessment.overall_recommendations,
    }


@router.get("/projects/{project_id}/documents/{document_id}/assessment")
async def get_latest_document_assessment(
    project_id: uuid.UUID,
    document_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    """Retrieves full assessment findings, citations, and deterministic completeness score."""
    await _check_project_access(project_id, user, db)

    a_res = await db.execute(
        select(ComplianceAssessment)
        .where(
            ComplianceAssessment.project_id == project_id,
            ComplianceAssessment.document_id == document_id,
        )
        .order_by(ComplianceAssessment.created_at.desc())
    )
    assessment = a_res.scalar_one_or_none()
    if not assessment:
        return {"assessment": None}

    # Fetch findings with clauses and evidence
    f_res = await db.execute(
        select(ComplianceFinding)
        .where(ComplianceFinding.assessment_id == assessment.id)
        .order_by(ComplianceFinding.status)
    )
    findings = f_res.scalars().all()

    findings_out = []
    for f in findings:
        clause = await db.get(RegulatoryClause, f.clause_id)
        ev_res = await db.execute(
            select(ComplianceEvidence).where(ComplianceEvidence.finding_id == f.id)
        )
        evidence = ev_res.scalars().all()

        findings_out.append({
            "id": str(f.id),
            "clause_id": str(f.clause_id),
            "clause_number": clause.clause_number if clause else "REQ",
            "clause_title": clause.title if clause else "Requirement",
            "official_text": clause.official_text if clause else "",
            "status": f.user_override_status or f.status,
            "original_status": f.status,
            "confidence": f.confidence,
            "evaluation_notes": f.evaluation_notes,
            "gap_description": f.gap_description,
            "remediation_recommendation": f.remediation_recommendation,
            "severity": f.severity,
            "is_accepted": f.is_accepted,
            "converted_to_risk_id": str(f.converted_to_risk_id) if f.converted_to_risk_id else None,
            "converted_to_deviation_id": str(f.converted_to_deviation_id) if f.converted_to_deviation_id else None,
            "evidence": [
                {
                    "id": str(ev.id),
                    "page_number": ev.page_number,
                    "section_number": ev.section_number,
                    "paragraph_number": ev.paragraph_number,
                    "cell_reference": ev.cell_reference,
                    "quoted_text": ev.quoted_text,
                }
                for ev in evidence
            ],
        })

    return {
        "assessment": {
            "id": str(assessment.id),
            "status": assessment.status,
            "completeness_score": assessment.completeness_score,
            "applied_standards": assessment.applied_standards,
            "coverage_summary": assessment.coverage_summary,
            "executive_summary": assessment.executive_summary,
            "gap_summary": assessment.gap_summary,
            "recommendations": assessment.overall_recommendations,
            "assessed_at": assessment.created_at.isoformat() if assessment.created_at else None,
            "findings": findings_out,
        }
    }


# --- Traceability Bridge Endpoints: Convert Finding to Risk / Deviation ---

@router.post("/projects/{project_id}/compliance-findings/{finding_id}/convert-to-risk")
async def api_convert_finding_to_risk(
    project_id: uuid.UUID,
    finding_id: uuid.UUID,
    body: ConvertToRiskRequest,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    """Converts a compliance gap finding directly into a Risk item in any chosen methodology."""
    await _check_project_access(project_id, user, db)

    try:
        risk = await convert_finding_to_risk(
            db=db,
            finding_id=finding_id,
            project_id=project_id,
            user_id=user.id,
            methodology=body.methodology,
            assigned_to_id=body.assigned_to_id,
        )
        return {
            "status": "success",
            "risk_id": str(risk.id),
            "risk_code": risk.risk_id,
            "methodology": risk.methodology,
            "normalized_risk_level": risk.normalized_risk_level,
            "message": f"Finding successfully converted to Risk {risk.risk_id} ({risk.methodology.upper()})",
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/projects/{project_id}/compliance-findings/{finding_id}/convert-to-deviation")
async def api_convert_finding_to_deviation(
    project_id: uuid.UUID,
    finding_id: uuid.UUID,
    body: ConvertToDeviationRequest,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    """Converts a compliance finding directly into a formal Deviation record."""
    await _check_project_access(project_id, user, db)

    finding = await db.get(ComplianceFinding, finding_id)
    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found")

    clause = await db.get(RegulatoryClause, finding.clause_id)
    clause_num = clause.clause_number if clause else "REQ"
    clause_title = clause.title if clause else "Regulatory Requirement"

    count_res = await db.execute(select(func.count(Deviation.id)).where(Deviation.project_id == project_id))
    dev_num = (count_res.scalar() or 0) + 1
    dev_id_code = f"DEV-{dev_num:03d}"

    title = body.title or f"Non-conformance with {clause_num}: {clause_title}"
    description = (
        f"Compliance gap identified during regulatory assessment:\n"
        f"Requirement: {clause_num} - {clause_title}\n"
        f"Observed Condition: {finding.gap_description or finding.evaluation_notes}\n"
        f"Remediation: {finding.remediation_recommendation or 'None specified'}"
    )

    deviation = Deviation(
        project_id=project_id,
        deviation_id=dev_id_code,
        title=title,
        description=description,
        status="open",
        impact_assessment=body.impact_assessment or f"Impacts compliance with {clause_num}",
        reported_by_id=user.id,
    )
    db.add(deviation)
    await db.flush()

    finding.converted_to_deviation_id = deviation.id
    db.add(finding)

    await record_event(
        db,
        event_type="deviation.created_from_finding",
        actor_id=user.id,
        project_id=project_id,
        artifact_type="deviation",
        artifact_id=str(deviation.id),
        description=f"Deviation {dev_id_code} created from compliance finding on {clause_num}",
    )
    await db.commit()
    await db.refresh(deviation)

    return {
        "status": "success",
        "deviation_id": str(deviation.id),
        "deviation_code": deviation.deviation_id,
        "title": deviation.title,
    }

