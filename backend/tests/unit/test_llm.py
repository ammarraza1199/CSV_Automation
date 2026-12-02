"""
Unit tests for the mock LLM provider.
"""
import asyncio
import json
import pytest

from app.agents.framework.llm import (
    MockLLMProvider,
    LLMMessage,
    LLMRequest,
    LLMResponse,
)


@pytest.mark.asyncio
async def test_mock_provider_returns_response():
    provider = MockLLMProvider()
    request = LLMRequest(
        messages=[
            LLMMessage(role="system", content="You are a requirements analyst."),
            LLMMessage(role="user", content="Extract requirements from: The system shall log all actions."),
        ],
        model="mock",
    )
    response = await provider.complete(request)
    assert isinstance(response, LLMResponse)
    assert response.provider == "mock"
    assert response.input_tokens > 0
    assert response.estimated_cost_usd == 0.0


@pytest.mark.asyncio
async def test_mock_requirements_extraction():
    provider = MockLLMProvider()
    request = LLMRequest(
        messages=[
            LLMMessage(role="system", content="Extract requirements."),
            LLMMessage(role="user", content="extract requirements from document"),
        ],
        model="mock",
    )
    response = await provider.complete(request)
    data = json.loads(response.content)
    assert "requirements" in data
    assert len(data["requirements"]) >= 1
    req = data["requirements"][0]
    assert "req_id" in req
    assert "statement" in req
    assert req["statement"].startswith("The system shall")


@pytest.mark.asyncio
async def test_mock_risk_analysis():
    provider = MockLLMProvider()
    request = LLMRequest(
        messages=[
            LLMMessage(role="system", content="Analyze risks."),
            LLMMessage(role="user", content="Identify risks for the system"),
        ],
        model="mock",
    )
    response = await provider.complete(request)
    data = json.loads(response.content)
    assert "risks" in data


@pytest.mark.asyncio
async def test_mock_provider_run_id_unique():
    provider = MockLLMProvider()
    request = LLMRequest(
        messages=[LLMMessage(role="user", content="hello")],
        model="mock",
    )
    r1 = await provider.complete(request)
    r2 = await provider.complete(request)
    assert r1.run_id != r2.run_id
