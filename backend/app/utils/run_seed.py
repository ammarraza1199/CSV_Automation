import asyncio
import sys
from pathlib import Path

backend_dir = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(backend_dir))

from app.db.session import engine, Base, AsyncSessionLocal
import app.models  # noqa: F401
from app.services.regulatory_seed import seed_regulatory_knowledge_base

async def main():
    print("Syncing tables...", flush=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Tables synchronized.", flush=True)
    
    print("Seeding regulatory knowledge base...", flush=True)
    async with AsyncSessionLocal() as session:
        count = await seed_regulatory_knowledge_base(session)
        print(f"Seeding completed successfully! Standards seeded/verified: {count}", flush=True)
    await engine.dispose()

if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
