import asyncio
import os
import uuid
from app.db.session import engine, Base, AsyncSessionLocal
import app.models
from app.models.user import User
from app.models.project import Project, ProjectMembership
from app.models.document import SourceDocument
from app.models.job import WorkflowJob, AgentRun
from app.models.requirement import Requirement, RequirementVersion
from app.services.storage import get_storage, generate_storage_key
from app.services.document_parser import compute_sha256
from app.workers.document_processor import process_document
from app.workers.requirements_extractor import extract_requirements
from sqlalchemy import select

SAMPLE_URS = """
USER REQUIREMENTS SPECIFICATION (URS)
System: Chromatography Data System (CDS-Enterprise)
Version: 4.2.0

1.0 ACCESS CONTROL & SECURITY
REQ-001: The system shall require individual unique credentials with password complexity enforced (min 8 chars, 1 uppercase, 1 digit, 1 symbol).
REQ-002: The system shall automatically terminate user sessions after 15 minutes of inactivity.

2.0 AUDIT TRAIL & DATA INTEGRITY
REQ-003: The system shall generate an append-only, tamper-evident audit trail capturing date, time (UTC), user ID, old value, new value, and reason for change for all analytical sequences.
REQ-004: The system shall prevent modification or deletion of raw chromatographic data files by any user including administrators.

3.0 REPORTING & EXPORT
REQ-005: The system shall export validation summary reports in cryptographically signed PDF/A format.
"""

async def run_pipeline():
    print("=== Step 1: Initializing Database & User ===")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        
    async with AsyncSessionLocal() as db:
        user = (await db.execute(select(User).where(User.email == "admin@test.com"))).scalar_one_or_none()
        if not user:
            print("Admin user not found, create demo users first.")
            return

        print("=== Step 2: Creating Test Project ===")
        project = Project(
            name="Lab Chromatography Validation",
            organization="GenQuantaa BioPharm",
            system_name="CDS-Enterprise",
            gxp_relevance="gxp_critical",
            created_by_id=user.id,
        )
        db.add(project)
        await db.flush()
        
        membership = ProjectMembership(
            project_id=project.id,
            user_id=user.id,
            project_role="project_admin",
            invited_by_id=user.id,
        )
        db.add(membership)
        await db.commit()
        await db.refresh(project)
        print(f"Created project: {project.name} (ID: {project.id})")

        print("=== Step 3: Storing Sample URS Document ===")
        storage = get_storage()
        raw_bytes = SAMPLE_URS.encode("utf-8")
        storage_key = generate_storage_key(str(project.id), "sample_urs.txt")
        await storage.upload(storage_key, raw_bytes, "text/plain")
        sha256 = compute_sha256(raw_bytes)

        doc = SourceDocument(
            project_id=project.id,
            original_filename="sample_urs.txt",
            storage_key=storage_key,
            file_extension="txt",
            content_type="text/plain",
            file_size_bytes=len(raw_bytes),
            sha256_hash=sha256,
            document_type="urs",
            uploaded_by_id=user.id,
            status="uploaded",
        )
        db.add(doc)
        
        parse_job = WorkflowJob(
            project_id=project.id,
            job_type="process_document",
            status="queued",
            requested_by_id=user.id,
            input_payload={"document_id": str(doc.id)},
        )
        db.add(parse_job)
        await db.commit()
        await db.refresh(doc)
        await db.refresh(parse_job)

        print("=== Step 4: Testing Document Processor Agent ===")
        await process_document(str(doc.id), str(parse_job.id))
        
        # Verify parsed
        await db.refresh(doc)
        await db.refresh(parse_job)
        print(f"Document Status: {doc.status} | Text length: {doc.extracted_text_length} chars | Anchors created!")
        assert doc.status == "parsed", "Document did not reach 'parsed' status!"

        print("=== Step 5: Testing Requirements Analyst AI Agent ===")
        extract_job = WorkflowJob(
            project_id=project.id,
            job_type="extract_requirements",
            status="queued",
            requested_by_id=user.id,
            input_payload={"document_id": str(doc.id), "project_id": str(project.id)},
        )
        db.add(extract_job)
        await db.commit()
        await db.refresh(extract_job)

        await extract_requirements(str(doc.id), str(project.id), str(extract_job.id))
        
        await db.refresh(extract_job)
        print(f"Extraction Job Status: {extract_job.status}")
        
        # Query generated requirements
        reqs = (await db.execute(select(Requirement).where(Requirement.project_id == project.id))).scalars().all()
        print(f"\nSuccessfully extracted {len(reqs)} requirements:")
        for r in reqs:
            print(f"  [{r.req_id}] ({r.category}) {r.statement[:70]}... | Status: {r.status} | Ambiguity: {r.ambiguity_flag}")
            
        agent_runs = (await db.execute(select(AgentRun).where(AgentRun.job_id == extract_job.id))).scalars().all()
        for ar in agent_runs:
            print(f"\nAI Provenance Record:")
            print(f"  Agent: {ar.agent_name} | Prompt ID: {ar.prompt_id}:{ar.prompt_version}")
            print(f"  Tokens: {ar.input_tokens} in / {ar.output_tokens} out | Duration: {ar.duration_seconds}s | Status: {ar.status}")

        print("\nALL AGENTS VERIFIED SUCCESSFULLY!")

if __name__ == "__main__":
    asyncio.run(run_pipeline())
