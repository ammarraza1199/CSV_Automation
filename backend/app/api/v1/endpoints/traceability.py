"""
Requirements Traceability Matrix (RTM) endpoints — bidirectional traceability,
deterministic coverage calculation, and trace link management.
"""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.deps import get_current_user_id
from app.db.session import get_db
from app.models.deviation import Deviation
from app.models.execution import Evidence, TestExecution
from app.models.project import Project, ProjectMembership
from app.models.requirement import Requirement
from app.models.risk import Risk
from app.models.test_case import TestCase
from app.models.traceability import TraceLink
from app.schemas import RTMEntry, RTMResponse, TraceLinkCreate, TraceLinkResponse
from app.services.audit import record_event

router = APIRouter(prefix="/projects/{project_id}/traceability", tags=["Traceability"])

WRITE_ROLES = {"administrator", "csv_engineer", "project_admin", "validation_engineer"}


async def _check_project_access(project_id: uuid.UUID, user, db: AsyncSession) -> None:
    project = await db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if user.role == "administrator":
        return
    result = await db.execute(
        select(ProjectMembership).where(
            ProjectMembership.project_id == project_id,
            ProjectMembership.user_id == user.id,
            ProjectMembership.is_active == True,
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Access denied")


@router.get("", response_model=RTMResponse)
@router.get("/", response_model=RTMResponse, include_in_schema=False)
@router.get("/rtm", response_model=RTMResponse)
async def get_project_rtm(
    project_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    """Compile real persisted forward and reverse traceability matrix for the project.
    Determines actual coverage without synthetic or fabricated data.
    """
    await _check_project_access(project_id, user, db)

    # 1. Load all project requirements
    reqs_res = await db.execute(
        select(Requirement)
        .where(Requirement.project_id == project_id)
        .order_by(Requirement.req_id.asc())
    )
    requirements = reqs_res.scalars().all()

    # 2. Load all project risks
    risks_res = await db.execute(
        select(Risk)
        .where(Risk.project_id == project_id)
        .order_by(Risk.risk_id.asc())
    )
    risks = {r.id: r for r in risks_res.scalars().all()}

    # 3. Load all project test cases
    tests_res = await db.execute(
        select(TestCase)
        .where(TestCase.project_id == project_id)
        .order_by(TestCase.test_id.asc())
    )
    test_cases = {t.id: t for t in tests_res.scalars().all()}

    # 4. Load all executions with evidence
    exec_res = await db.execute(
        select(TestExecution)
        .options(selectinload(TestExecution.evidence))
        .join(TestCase, TestExecution.test_case_id == TestCase.id)
        .where(TestCase.project_id == project_id)
    )
    executions = exec_res.scalars().all()
    test_to_executions: dict[uuid.UUID, list[TestExecution]] = {}
    for ex in executions:
        test_to_executions.setdefault(ex.test_case_id, []).append(ex)

    # 5. Load all project trace links
    links_res = await db.execute(
        select(TraceLink).where(TraceLink.project_id == project_id)
    )
    links = links_res.scalars().all()

    # Map requirement -> risks, requirement -> test_cases, risk -> test_cases
    req_to_risks: dict[uuid.UUID, set[uuid.UUID]] = {}
    req_to_tests: dict[uuid.UUID, set[uuid.UUID]] = {}
    risk_to_tests: dict[uuid.UUID, set[uuid.UUID]] = {}

    for l in links:
        if l.link_type == "requirement_to_risk" and l.source_type == "requirement" and l.target_type == "risk":
            req_to_risks.setdefault(l.source_id, set()).add(l.target_id)
        elif l.link_type == "requirement_to_test_case" and l.source_type == "requirement" and l.target_type == "test_case":
            req_to_tests.setdefault(l.source_id, set()).add(l.target_id)
        elif l.link_type == "risk_to_test_case" and l.source_type == "risk" and l.target_type == "test_case":
            risk_to_tests.setdefault(l.source_id, set()).add(l.target_id)

    # 6. Load deviations
    devs_res = await db.execute(
        select(Deviation).where(Deviation.project_id == project_id)
    )
    deviations = devs_res.scalars().all()
    exec_to_devs: dict[uuid.UUID, list[Deviation]] = {}
    for d in deviations:
        if d.test_execution_id:
            exec_to_devs.setdefault(d.test_execution_id, []).append(d)

    # Build RTM entries
    entries: list[RTMEntry] = []
    covered_count = 0

    for req in requirements:
        # Resolve linked risks
        linked_risk_ids = req_to_risks.get(req.id, set())
        linked_risks = [
            {"id": str(r_id), "risk_id": risks[r_id].risk_id, "status": risks[r_id].status, "failure_mode": risks[r_id].failure_mode}
            for r_id in linked_risk_ids if r_id in risks
        ]

        # Resolve linked test cases (directly or via risk)
        direct_test_ids = req_to_tests.get(req.id, set())
        for r_id in linked_risk_ids:
            direct_test_ids |= risk_to_tests.get(r_id, set())

        linked_tests = [
            {"id": str(t_id), "test_id": test_cases[t_id].test_id, "title": test_cases[t_id].title, "status": test_cases[t_id].status}
            for t_id in direct_test_ids if t_id in test_cases
        ]

        # Resolve executions & evidence
        linked_execs = []
        linked_evidence = []
        linked_devs = []

        for t_id in direct_test_ids:
            for ex in test_to_executions.get(t_id, []):
                linked_execs.append({
                    "id": str(ex.id),
                    "test_id": test_cases[t_id].test_id if t_id in test_cases else "",
                    "status": ex.status,
                    "started_at": ex.started_at.isoformat() if ex.started_at else None,
                })
                for ev in ex.evidence:
                    linked_evidence.append({
                        "id": str(ev.id),
                        "filename": ev.original_filename,
                        "sha256": ev.sha256_hash,
                    })
                for dev in exec_to_devs.get(ex.id, []):
                    linked_devs.append({
                        "id": str(dev.id),
                        "deviation_id": dev.deviation_id,
                        "status": dev.status,
                        "title": dev.title,
                    })

        # A requirement is considered covered if it has at least one test case and at least one passing execution
        has_tests = len(linked_tests) > 0
        has_passed_exec = any(ex["status"] == "passed" for ex in linked_execs)
        is_covered = has_tests and has_passed_exec

        if is_covered:
            covered_count += 1

        entries.append(
            RTMEntry(
                requirement_id=req.id,
                req_id=req.req_id,
                statement=req.statement,
                category=req.category,
                requirement_status=req.status,
                risks=linked_risks,
                test_cases=linked_tests,
                executions=linked_execs,
                evidence=linked_evidence,
                deviations=linked_devs,
                is_fully_covered=is_covered,
            )
        )

    coverage_pct = round((covered_count / len(requirements) * 100), 2) if requirements else 0.0

    return RTMResponse(
        project_id=project_id,
        total_requirements=len(requirements),
        covered_requirements=covered_count,
        coverage_percentage=coverage_pct,
        total_risks=len(risks),
        total_test_cases=len(test_cases),
        total_executions=len(executions),
        entries=entries,
    )


@router.post("/links", response_model=TraceLinkResponse, status_code=status.HTTP_201_CREATED)
async def create_trace_link(
    project_id: uuid.UUID,
    body: TraceLinkCreate,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)
    if user.role not in WRITE_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Role '{user.role}' cannot create traceability links.",
        )

    link = TraceLink(
        project_id=project_id,
        link_type=body.link_type,
        source_type=body.source_type,
        source_id=body.source_id,
        target_type=body.target_type,
        target_id=body.target_id,
        rationale=body.rationale,
        status="confirmed",
        is_ai_proposed=False,
    )
    db.add(link)
    await record_event(
        db,
        event_type="trace_link.created",
        actor_id=user.id,
        project_id=project_id,
        artifact_type="trace_link",
        artifact_id=str(link.id),
        description=f"Trace link {body.link_type} created between {body.source_type}:{body.source_id} and {body.target_type}:{body.target_id}",
    )
    await db.commit()
    await db.refresh(link)
    return link


@router.delete("/links/{link_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_trace_link(
    project_id: uuid.UUID,
    link_id: uuid.UUID,
    user=Depends(get_current_user_id),
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    await _check_project_access(project_id, user, db)
    if user.role not in WRITE_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Role '{user.role}' cannot delete traceability links.",
        )
    link = await db.get(TraceLink, link_id)
    if not link or link.project_id != project_id:
        raise HTTPException(status_code=404, detail="Trace link not found")
    await db.delete(link)
    await record_event(
        db,
        event_type="trace_link.deleted",
        actor_id=user.id,
        project_id=project_id,
        artifact_type="trace_link",
        artifact_id=str(link_id),
        description=f"Trace link {link_id} deleted by {user.email}",
    )
    await db.commit()
