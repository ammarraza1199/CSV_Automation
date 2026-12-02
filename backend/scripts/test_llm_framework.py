"""
Integration test for app.agents.framework.llm with Google Gemini provider.
"""
import asyncio
import json
import sys
from pathlib import Path

# Add backend dir to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.config import settings
from app.agents.framework.llm import (
    get_llm_provider,
    LLMRequest,
    LLMMessage,
)

async def test_gemini_integration():
    print("=" * 60)
    print("Testing App LLM Gateway with Provider:", settings.AI_PROVIDER)
    print("Default Model:", settings.AI_DEFAULT_MODEL)
    print("Google API Key set:", bool(settings.GOOGLE_API_KEY))
    print("=" * 60)

    prov = get_llm_provider()
    print("Active Provider Class:", prov.__class__.__name__)
    print("Active Provider Name:", prov.name)

    req = LLMRequest(
        messages=[
            LLMMessage(role="system", content="You are a GAMP 5 CSV Validation Specialist. Output strictly valid JSON."),
            LLMMessage(
                role="user",
                content=(
                    "Extract 1 requirement from this sentence: "
                    "'The system shall enforce 21 CFR Part 11 compliant electronic signatures for all CoA releases.' "
                    "Return a JSON object with a 'requirements' array where each object has: "
                    "'req_id', 'statement', 'category' (regulatory)."
                )
            )
        ],
        model=settings.AI_DEFAULT_MODEL,
        temperature=0.2,
        response_format={"type": "json_object"}
    )

    print("\nSending completion request to Gemini...")
    res = await prov.complete(req)

    print(f"\n[SUCCESS] Response from Gemini (HTTP 200 OK):")
    print(f"Model used: {res.model}")
    print(f"Tokens: {res.input_tokens} in, {res.output_tokens} out")
    print(f"Duration: {res.duration_seconds:.2f}s")
    print(f"Estimated Cost: ${res.estimated_cost_usd:.6f}")
    print("\nGenerated Content:")
    parsed = json.loads(res.content)
    print(json.dumps(parsed, indent=2))

if __name__ == "__main__":
    asyncio.run(test_gemini_integration())
