import asyncio
import traceback
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.workers.document_processor import process_document

async def run():
    try:
        await process_document('7eb24ec8-7e95-4c28-aa38-a5a11006b5f8', '53fb0f07050f48a8a4b96831754abfc7')
        print("[SUCCESS] DOCUMENT PROCESSED VIA WORKER!", flush=True)
    except Exception as e:
        print(f"[ERROR] {e}", flush=True)
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(run())

