import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.db.session import AsyncSessionLocal
from app.models.document import SourceDocument
from app.models.job import WorkflowJob
from sqlalchemy import select

async def main():
    async with AsyncSessionLocal() as db:
        docs = (await db.execute(select(SourceDocument))).scalars().all()
        print(f"DOCS COUNT: {len(docs)}", flush=True)
        for d in docs:
            print(f"  ID={d.id}, name={d.original_filename}, status={d.status}, error={d.parse_error}, chars={d.extracted_text_length}", flush=True)
        jobs = (await db.execute(select(WorkflowJob))).scalars().all()
        print(f"JOBS COUNT: {len(jobs)}", flush=True)
        for j in jobs:
            print(f"  JOB ID={j.id}, type={j.job_type}, status={j.status}, error={j.error_message}", flush=True)

if __name__ == "__main__":
    asyncio.run(main())

