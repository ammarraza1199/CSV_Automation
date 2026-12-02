"""
Test Gemini Extraction Agent on actual SAMPLE_GXP_SYSTEM_SPECIFICATION.txt.
"""
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.config import settings
from app.agents.framework.llm import get_llm_provider, LLMRequest, LLMMessage
from app.workers.requirements_extractor import SYSTEM_PROMPT

async def test_full_sample_extraction():
    sample_path = Path(__file__).resolve().parent.parent.parent / "docs" / "testing" / "SAMPLE_GXP_SYSTEM_SPECIFICATION.txt"
    with open(sample_path, "r", encoding="utf-8") as f:
        sample_text = f.read()

    print("=" * 65)
    print("Testing Gemini Extraction Agent on Sample GxP Specification")
    print(f"Sample length: {len(sample_text)} characters")
    print(f"LLM Provider: {settings.AI_PROVIDER} ({settings.AI_DEFAULT_MODEL})")
    print("=" * 65)

    prov = get_llm_provider()

    req = LLMRequest(
        messages=[
            LLMMessage(role="system", content=SYSTEM_PROMPT),
            LLMMessage(
                role="user",
                content=f"""Extract requirements from the following document.
Document: SAMPLE_GXP_SYSTEM_SPECIFICATION.txt
Type: user_requirements_specification

--- DOCUMENT TEXT ---
{sample_text[:12000]}
--- END DOCUMENT ---

Start requirement numbering from REQ-001."""
            )
        ],
        model=settings.AI_DEFAULT_MODEL,
        temperature=0.1,
        response_format={"type": "json_object"}
    )

    print("Calling Gemini to extract requirements from GxP document...")
    res = await prov.complete(req)

    print(f"\n[SUCCESS] Extraction completed in {res.duration_seconds:.2f}s!")
    print(f"Tokens: {res.input_tokens} in, {res.output_tokens} out")

    parsed = json.loads(res.content)
    extracted = parsed.get("requirements", [])
    print(f"\nExtracted {len(extracted)} Requirements:")
    for idx, r in enumerate(extracted, 1):
        flags = []
        if r.get("ambiguity_flag"): flags.append("AMBIGUOUS")
        if r.get("testability_flag") is False or r.get("low_testability"): flags.append("LOW_TESTABILITY")
        if r.get("duplication_flag"): flags.append("DUPLICATE")
        if r.get("conflict_flag"): flags.append("CONFLICT")
        flag_str = f" [{', '.join(flags)}]" if flags else ""
        print(f"  {idx}. {r.get('req_id')}: {r.get('statement')} ({r.get('category')}){flag_str}")

if __name__ == "__main__":
    asyncio.run(test_full_sample_extraction())

