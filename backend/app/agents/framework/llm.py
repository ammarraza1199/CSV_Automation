"""
Provider-independent LLM gateway with mock support.
"""
from __future__ import annotations

import time
import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class LLMMessage(BaseModel):
    role: str  # system | user | assistant
    content: str


class LLMRequest(BaseModel):
    messages: list[LLMMessage]
    model: str
    temperature: float = 0.2
    max_tokens: int = 4096
    response_format: dict | None = None  # For structured outputs


class LLMResponse(BaseModel):
    run_id: str
    provider: str
    model: str
    content: str
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: float
    duration_seconds: float
    finish_reason: str


class LLMProvider(ABC):
    @abstractmethod
    async def complete(self, request: LLMRequest) -> LLMResponse:
        pass

    @property
    @abstractmethod
    def name(self) -> str:
        pass


class MockLLMProvider(LLMProvider):
    """
    Deterministic mock for tests. Returns a fixed structured response.
    """

    @property
    def name(self) -> str:
        return "mock"

    async def complete(self, request: LLMRequest) -> LLMResponse:
        run_id = str(uuid.uuid4())
        # Extract the last user message to provide context-aware mocks
        last_user_msg = next(
            (m.content for m in reversed(request.messages) if m.role == "user"), ""
        )

        # Determine what kind of response to generate based on prompt content
        content = self._generate_mock_response(last_user_msg, request)

        return LLMResponse(
            run_id=run_id,
            provider="mock",
            model=request.model,
            content=content,
            input_tokens=len(" ".join(m.content for m in request.messages)) // 4,
            output_tokens=len(content) // 4,
            estimated_cost_usd=0.0,
            duration_seconds=0.1,
            finish_reason="stop",
        )

    def _generate_mock_response(self, prompt: str, request: LLMRequest) -> str:
        import json

        prompt_lower = prompt.lower()

        if "extract requirement" in prompt_lower or "requirements" in prompt_lower:
            return json.dumps({
                "requirements": [
                    {
                        "req_id": "REQ-MOCK-001",
                        "statement": "The system shall provide secure user authentication.",
                        "category": "security",
                        "source_excerpt": "The system must authenticate users securely.",
                        "ambiguity_flag": False,
                        "duplication_flag": False,
                        "conflict_flag": False,
                        "testability_flag": True,
                        "ai_notes": "Mock requirement extracted for testing.",
                    },
                    {
                        "req_id": "REQ-MOCK-002",
                        "statement": "The system shall maintain an audit trail of all user actions.",
                        "category": "audit_trail",
                        "source_excerpt": "All actions must be logged.",
                        "ambiguity_flag": False,
                        "duplication_flag": False,
                        "conflict_flag": False,
                        "testability_flag": True,
                        "ai_notes": "Mock audit trail requirement.",
                    },
                ],
                "extraction_notes": "Mock extraction — replace with real AI provider in production.",
            })

        if "risk" in prompt_lower:
            return json.dumps({
                "risks": [
                    {
                        "risk_id": "RISK-MOCK-001",
                        "failure_mode": "Unauthorized access to patient data",
                        "cause": "Weak authentication mechanism",
                        "effect": "Data breach, regulatory non-compliance",
                        "impact_description": "High impact on data integrity and confidentiality",
                        "proposed_controls": "Implement MFA and role-based access control",
                    }
                ],
                "analysis_notes": "Mock risk analysis for testing.",
            })

        if "test" in prompt_lower or "test case" in prompt_lower:
            return json.dumps({
                "test_cases": [
                    {
                        "test_id": "TC-MOCK-001",
                        "title": "Verify user login with valid credentials",
                        "objective": "Ensure users can log in with correct credentials",
                        "preconditions": "User account exists and is active",
                        "test_data": "Username: testuser@example.com, Password: ValidPass123!",
                        "steps": [
                            {"step_num": 1, "action": "Navigate to login page", "expected_result": "Login form displayed", "evidence_required": False},
                            {"step_num": 2, "action": "Enter valid credentials", "expected_result": "Fields accepted", "evidence_required": False},
                            {"step_num": 3, "action": "Click Login", "expected_result": "User redirected to dashboard", "evidence_required": True},
                        ],
                        "evidence_requirements": "Screenshot of dashboard after successful login",
                    }
                ],
                "generation_notes": "Mock test cases for testing.",
            })

        # Generic fallback
        return json.dumps({
            "status": "mock_response",
            "message": "This is a mock LLM response. Configure a real AI provider.",
            "prompt_preview": prompt[:100],
        })


class OpenAIProvider(LLMProvider):
    def __init__(self):
        if not settings.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is not configured")
        import openai
        self._client = openai.AsyncOpenAI(
            api_key=settings.OPENAI_API_KEY,
            organization=settings.OPENAI_ORG_ID or None,
        )

    @property
    def name(self) -> str:
        return "openai"

    async def complete(self, request: LLMRequest) -> LLMResponse:
        run_id = str(uuid.uuid4())
        start = time.perf_counter()
        messages = [{"role": m.role, "content": m.content} for m in request.messages]
        kwargs: dict[str, Any] = {
            "model": request.model,
            "messages": messages,
            "temperature": request.temperature,
            "max_tokens": request.max_tokens,
        }
        if request.response_format:
            kwargs["response_format"] = request.response_format

        response = await self._client.chat.completions.create(**kwargs)
        duration = time.perf_counter() - start

        usage = response.usage
        # Rough cost estimate (per 1K tokens, GPT-4o-mini rates)
        cost = ((usage.prompt_tokens * 0.00015) + (usage.completion_tokens * 0.0006)) / 1000

        return LLMResponse(
            run_id=run_id,
            provider="openai",
            model=request.model,
            content=response.choices[0].message.content or "",
            input_tokens=usage.prompt_tokens,
            output_tokens=usage.completion_tokens,
            estimated_cost_usd=cost,
            duration_seconds=duration,
            finish_reason=response.choices[0].finish_reason or "stop",
        )


class GoogleGeminiProvider(LLMProvider):
    """
    Google Gemini LLM provider via asynchronous HTTP REST API.
    Supports gemini-flash-lite-latest, gemini-flash-latest, and automatic retry
    with exponential backoff and model failover on 503/429 high demand spikes.
    """

    FALLBACK_MODELS = ["gemini-flash-lite-latest", "gemini-flash-latest", "gemini-2.5-flash-lite"]

    def __init__(self):
        if not settings.GOOGLE_API_KEY:
            raise ValueError("GOOGLE_API_KEY is not configured")
        self.api_key = settings.GOOGLE_API_KEY
        self.base_url = "https://generativelanguage.googleapis.com/v1beta"

    @property
    def name(self) -> str:
        return "google"

    async def complete(self, request: LLMRequest) -> LLMResponse:
        import asyncio
        import httpx

        run_id = str(uuid.uuid4())
        start = time.perf_counter()

        model = request.model
        # Map generic or OpenAI default model names to active Gemini models
        if model in ("gpt-4o-mini", "mock", "gemini-1.5-flash", "default", "gemini-flash", "google", "gemini"):
            model = settings.AI_DEFAULT_MODEL or "gemini-flash-lite-latest"
        if not model.startswith("gemini") and not model.startswith("models/"):
            model = "gemini-flash-lite-latest"

        primary_model = model.replace("models/", "")
        candidate_models = [primary_model] + [m for m in self.FALLBACK_MODELS if m != primary_model]

        system_instruction = None
        contents = []
        for m in request.messages:
            if m.role == "system":
                system_instruction = {"parts": [{"text": m.content}]}
            else:
                role = "user" if m.role == "user" else "model"
                contents.append({"role": role, "parts": [{"text": m.content}]})

        if not contents:
            contents = [{"role": "user", "parts": [{"text": "Execute request"}]}]

        payload: dict[str, Any] = {
            "contents": contents,
            "generationConfig": {
                "temperature": request.temperature,
                "maxOutputTokens": request.max_tokens,
            },
        }
        if system_instruction:
            payload["systemInstruction"] = system_instruction

        if (request.response_format and request.response_format.get("type") == "json_object") or \
           (system_instruction and "json" in system_instruction.get("parts", [{}])[0].get("text", "").lower()):
            payload["generationConfig"]["responseMimeType"] = "application/json"

        last_error = None
        async with httpx.AsyncClient(timeout=90.0) as client:
            for current_model in candidate_models:
                url = f"{self.base_url}/models/{current_model}:generateContent?key={self.api_key}"
                # Retry loop per model on transient 503 / 429
                for attempt in range(1, 4):
                    try:
                        resp = await client.post(url, json=payload)
                        if resp.status_code == 200:
                            data = resp.json()
                            candidates = data.get("candidates", [])
                            content_text = ""
                            if candidates:
                                parts = candidates[0].get("content", {}).get("parts", [])
                                if parts:
                                    content_text = parts[0].get("text", "")

                            # Strip markdown fences if present
                            if content_text.startswith("```json"):
                                content_text = content_text[7:]
                            elif content_text.startswith("```"):
                                content_text = content_text[3:]
                            if content_text.endswith("```"):
                                content_text = content_text[:-3]
                            content_text = content_text.strip()

                            duration = time.perf_counter() - start
                            usage = data.get("usageMetadata", {})
                            prompt_tokens = usage.get("promptTokenCount", len(" ".join(m.content for m in request.messages)) // 4)
                            candidates_tokens = usage.get("candidatesTokenCount", len(content_text) // 4)
                            cost = ((prompt_tokens * 0.000075) + (candidates_tokens * 0.0003)) / 1000

                            return LLMResponse(
                                run_id=run_id,
                                provider="google",
                                model=current_model,
                                content=content_text,
                                input_tokens=prompt_tokens,
                                output_tokens=candidates_tokens,
                                estimated_cost_usd=cost,
                                duration_seconds=duration,
                                finish_reason=candidates[0].get("finishReason", "stop") if candidates else "stop",
                            )

                        # Check for transient capacity / rate limit error
                        if resp.status_code in (503, 429, 500, 502):
                            logger.warning(
                                f"Gemini {current_model} returned {resp.status_code} (attempt {attempt}/3). Backing off...",
                                status=resp.status_code
                            )
                            last_error = f"Gemini API error ({resp.status_code}): {resp.text}"
                            await asyncio.sleep(2.0 * attempt)
                            continue
                        else:
                            # Other status codes (e.g. 404 or bad request) -> failover immediately to next model
                            last_error = f"Gemini API error ({resp.status_code}): {resp.text}"
                            logger.warning(f"Gemini {current_model} failed with {resp.status_code}, trying alternative model...")
                            break
                    except (httpx.ReadTimeout, httpx.ConnectTimeout) as e:
                        logger.warning(f"Gemini {current_model} timed out (attempt {attempt}/3): {e}")
                        last_error = f"Timeout connecting to Gemini: {e}"
                        await asyncio.sleep(2.0 * attempt)
                        continue
                    except Exception as e:
                        last_error = str(e)
                        break

        raise RuntimeError(f"All Gemini models exhausted. Last error: {last_error}")


def get_llm_provider() -> LLMProvider:
    provider_name = settings.AI_PROVIDER
    if provider_name in ("google", "gemini"):
        return GoogleGeminiProvider()
    elif provider_name == "openai":
        return OpenAIProvider()
    elif provider_name == "mock":
        return MockLLMProvider()
    else:
        logger.warning(
            "Unknown AI provider, falling back to mock",
            provider=provider_name,
        )
        return MockLLMProvider()


# Singleton provider (lazy-initialized)
_provider: LLMProvider | None = None


def provider() -> LLMProvider:
    global _provider
    if _provider is None:
        _provider = get_llm_provider()
    return _provider
