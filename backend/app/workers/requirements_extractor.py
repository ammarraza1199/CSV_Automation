"""
Requirements extractor worker — runs AI-based extraction on parsed documents.
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from sqlalchemy import select

from app.agents.framework.llm import LLMMessage, LLMRequest, provider
from app.core.logging import get_logger
from app.db.session import AsyncSessionLocal
from app.models.document import SourceAnchor, SourceDocument
from app.models.job import AgentRun, WorkflowJob
from app.models.requirement import Requirement, RequirementVersion
from app.services.storage import get_storage

logger = get_logger(__name__)

EXTRACTION_PROMPT_ID = "requirements_analyst_v1"
EXTRACTION_PROMPT_VERSION = "1.0.0"

SYSTEM_PROMPT = """You are a Requirements Analyst specializing in Computerized System Validation (CSV) 
for pharmaceutical, biotechnology, and medical device organizations.

Your task is to extract requirements from the provided document text.

For each requirement:
1. Write an atomic, testable requirement statement starting with "The system shall..."
2. Identify the category (functional, performance, security, data_integrity, audit_trail, 
   user_management, interface, regulatory, operational, other)
3. Provide the original source excerpt
4. Flag ambiguity, duplication, conflict, or testability issues
5. Assign a sequential requirement ID

Return ONLY valid JSON in this exact format:
{
  "requirements": [
    {
      "req_id": "REQ-XXX",
      "statement": "The system shall...",
      "category": "functional",
      "source_excerpt": "...",
      "ambiguity_flag": false,
      "duplication_flag": false,
      "conflict_flag": false,
      "testability_flag": true,
      "ai_notes": "..."
    }
  ],
  "extraction_notes": "..."
}

IMPORTANT:
- Never invent requirements not supported by the source text
- Never fill in missing acceptance criteria
- Flag ambiguous requirements rather than guessing at intent
- Every requirement must be traceable to the source text"""


async def extract_requirements(document_id: str, project_id: str, job_id: str) -> None:
    import asyncio
    doc_uuid = uuid.UUID(document_id)
    job_uuid = uuid.UUID(job_id) if job_id else None

    async with AsyncSessionLocal() as db:
        # Update job status
        job = None
        if job_uuid:
            for _ in range(5):
                job = await db.get(WorkflowJob, job_uuid)
                if job:
                    break
                await asyncio.sleep(0.2)
            if job:
                job.status = "running"
                job.started_at = datetime.now(timezone.utc)
                await db.commit()

        # Fetch document
        doc = None
        for _ in range(5):
            doc = await db.get(SourceDocument, doc_uuid)
            if doc:
                break
            await asyncio.sleep(0.2)

        if not doc or doc.status not in ("parsed", "processed"):
            status_str = getattr(doc, 'status', None)
            raise ValueError(f"Document {document_id} not found or not parsed (status: {status_str})")

        try:
            # Download full text from storage
            storage = get_storage()
            data = await storage.download(doc.storage_key)

            from app.services.document_parser import parse_document
            parsed = parse_document(data, doc.file_extension)
            document_text = parsed["text"][:40000]  # Token limit guard

            # Get existing req count for numbering
            from sqlalchemy import func
            result = await db.execute(
                select(func.count(Requirement.id)).where(
                    Requirement.project_id == uuid.UUID(project_id)
                )
            )
            existing_count = result.scalar() or 0

            # Build LLM request
            llm = provider()
            request = LLMRequest(
                messages=[
                    LLMMessage(role="system", content=SYSTEM_PROMPT),
                    LLMMessage(
                        role="user",
                        content=f"""Extract requirements from the following document.

Document: {doc.original_filename}
Type: {doc.document_type}

--- DOCUMENT TEXT ---
{document_text}
--- END DOCUMENT ---

Start requirement numbering from REQ-{existing_count + 1:03d}.""",
                    ),
                ],
                model=llm.name if hasattr(llm, 'name') else "mock",
                temperature=0.1,
            )

            # Record agent run
            agent_run = AgentRun(
                job_id=uuid.UUID(job_id),
                agent_name="requirements_analyst",
                prompt_id=EXTRACTION_PROMPT_ID,
                prompt_version=EXTRACTION_PROMPT_VERSION,
                provider=llm.name if hasattr(llm, 'name') else "mock",
                model=request.model,
                input_manifest={"document_id": document_id, "project_id": project_id},
                started_at=datetime.now(timezone.utc),
                status="running",
                attempt_number=1,
            )
            db.add(agent_run)
            await db.commit()

            # Call LLM
            response = await llm.complete(request)

            # Parse response
            raw_output = response.content
            try:
                output_data = json.loads(raw_output)
                schema_valid = True
                validation_errors = []
            except json.JSONDecodeError as e:
                output_data = {}
                schema_valid = False
                validation_errors = [str(e)]

            # Update agent run
            agent_run.raw_output = raw_output
            agent_run.structured_output = output_data
            agent_run.schema_validation_passed = schema_valid
            agent_run.validation_errors = validation_errors
            agent_run.input_tokens = response.input_tokens
            agent_run.output_tokens = response.output_tokens
            agent_run.estimated_cost_usd = response.estimated_cost_usd
            agent_run.duration_seconds = response.duration_seconds
            agent_run.completed_at = datetime.now(timezone.utc)
            agent_run.status = "complete" if schema_valid else "failed"

            if not schema_valid:
                raise ValueError(f"LLM output failed schema validation: {validation_errors}")

            # Persist requirements
            requirements_data = output_data.get("requirements", [])
            created_count = 0

            for req_data in requirements_data:
                # Find the best matching source anchor
                anchor_id = None
                source_excerpt = req_data.get("source_excerpt", "")

                req = Requirement(
                    project_id=uuid.UUID(project_id),
                    req_id=req_data.get("req_id", f"REQ-{existing_count + created_count + 1:03d}"),
                    current_version=1,
                    status="draft",
                    category=req_data.get("category", "functional"),
                    statement=req_data.get("statement", ""),
                    source_document_id=doc.id,
                    source_anchor_id=anchor_id,
                    source_excerpt=source_excerpt,
                    is_ai_generated=True,
                    ambiguity_flag=req_data.get("ambiguity_flag", False),
                    duplication_flag=req_data.get("duplication_flag", False),
                    conflict_flag=req_data.get("conflict_flag", False),
                    testability_flag=req_data.get("testability_flag", True),
                    ai_notes=req_data.get("ai_notes"),
                    created_by_id=job.requested_by_id if job else None,
                )
                db.add(req)
                await db.flush()  # Get ID for version record

                # Create initial version record
                version = RequirementVersion(
                    requirement_id=req.id,
                    version_number=1,
                    statement=req.statement,
                    status=req.status,
                    category=req.category,
                    change_reason="Initial AI extraction",
                    changed_by_id=job.requested_by_id,
                    snapshot={
                        "statement": req.statement,
                        "category": req.category,
                        "ai_notes": req.ai_notes,
                        "source_excerpt": source_excerpt,
                    },
                )
                db.add(version)
                created_count += 1

            await db.commit()

            # Update job
            if job:
                job.status = "complete"
                job.completed_at = datetime.now(timezone.utc)
                job.result_payload = {
                    "requirements_created": created_count,
                    "agent_run_id": str(agent_run.id),
                }
                await db.commit()

            logger.info(
                "Requirements extracted",
                document_id=document_id,
                requirements_created=created_count,
            )

        except Exception as exc:
            if job:
                job.status = "failed"
                job.error_message = str(exc)
                job.completed_at = datetime.now(timezone.utc)
                await db.commit()
            logger.error("Requirements extraction failed", error=str(exc))
            raise
