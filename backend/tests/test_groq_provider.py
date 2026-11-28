"""Focused tests for centralized Groq LLM provider, capability registry, retries, and validation."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from groq import APIStatusError, APITimeoutError, RateLimitError
from pydantic import BaseModel

from app.ai.llm.base import LLMProviderError
from app.ai.llm.groq_provider import GroqLLMProvider
from app.ai.llm.registry import get_model_capabilities
from app.config import Settings


class SampleSchema(BaseModel):
    answer: str
    count: int


def _make_completion(content: str, prompt_tokens: int = 10, completion_tokens: int = 5) -> SimpleNamespace:
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
        usage=SimpleNamespace(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
        ),
    )


def test_model_capability_registry() -> None:
    llama70 = get_model_capabilities("llama-3.3-70b-versatile")
    assert llama70.supports_json_object is True
    assert llama70.supports_json_schema is False

    gpt_oss = get_model_capabilities("openai/gpt-oss-120b")
    assert gpt_oss.supports_json_schema is True

    unknown = get_model_capabilities("some-future-model")
    assert unknown.supports_json_object is True
    assert unknown.supports_json_schema is False


@pytest.mark.asyncio
async def test_groq_provider_missing_key_raises_not_configured() -> None:
    provider = GroqLLMProvider(Settings(groq_api_key=""))
    with pytest.raises(LLMProviderError) as exc:
        await provider.generate(messages=[{"role": "user", "content": "hi"}])
    assert exc.value.code == "LLM_NOT_CONFIGURED"


@pytest.mark.asyncio
async def test_groq_provider_structured_json_fenced_parsing_and_capabilities() -> None:
    settings = Settings(groq_api_key="gsk_test_key_123", groq_model="llama-3.3-70b-versatile")
    provider = GroqLLMProvider(settings)

    mock_create = AsyncMock(
        return_value=_make_completion('```json\n{"answer": "ok", "count": 2}\n```', 40, 12)
    )
    provider._client = MagicMock()
    provider._client.chat.completions.create = mock_create

    resp = await provider.generate(
        messages=[{"role": "user", "content": "test"}],
        response_schema=SampleSchema,
    )
    assert isinstance(resp.parsed, SampleSchema)
    assert resp.parsed.answer == "ok"
    assert resp.parsed.count == 2
    assert resp.usage.total_tokens == 52
    assert resp.provider == "groq"

    _, kwargs = mock_create.call_args
    assert kwargs["response_format"] == {"type": "json_object"}

    # Model supporting json_schema sends json_schema response_format
    await provider.generate(
        messages=[{"role": "user", "content": "test"}],
        response_schema=SampleSchema,
        model="openai/gpt-oss-120b",
    )
    _, kwargs2 = mock_create.call_args
    assert kwargs2["response_format"]["type"] == "json_schema"


@pytest.mark.asyncio
async def test_groq_provider_retries_rate_limits_and_handles_failures() -> None:
    settings = Settings(groq_api_key="gsk_test_key_123", groq_max_retries=3)
    provider = GroqLLMProvider(settings)
    provider._client = MagicMock()

    req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    resp_429 = httpx.Response(429, request=req)
    rate_err = RateLimitError("rate limited", response=resp_429, body=None)
    timeout_err = APITimeoutError(request=req)

    # Succeeds on 3rd attempt after 429 + timeout
    provider._client.chat.completions.create = AsyncMock(
        side_effect=[rate_err, timeout_err, _make_completion('{"answer": "recovered", "count": 1}')]
    )
    with patch("app.ai.llm.groq_provider.asyncio.sleep", new=AsyncMock()):
        out = await provider.generate(
            messages=[{"role": "user", "content": "retry"}],
            response_schema=SampleSchema,
        )
    assert isinstance(out.parsed, SampleSchema)
    assert out.parsed.answer == "recovered"
    assert provider._client.chat.completions.create.await_count == 3

    # Exhausted retries raises LLM_UNAVAILABLE
    provider._client.chat.completions.create = AsyncMock(side_effect=[rate_err, rate_err, rate_err])
    with (
        patch("app.ai.llm.groq_provider.asyncio.sleep", new=AsyncMock()),
        pytest.raises(LLMProviderError) as e_unavail,
    ):
        await provider.generate(messages=[{"role": "user", "content": "fail"}])
    assert e_unavail.value.code == "LLM_UNAVAILABLE"

    # Non-retryable 400 error fails immediately without retry
    resp_400 = httpx.Response(400, request=req)
    bad_req = APIStatusError("bad request", response=resp_400, body=None)
    provider._client.chat.completions.create = AsyncMock(side_effect=bad_req)
    with pytest.raises(LLMProviderError) as e_rej:
        await provider.generate(messages=[{"role": "user", "content": "bad"}])
    assert e_rej.value.code == "LLM_REQUEST_REJECTED"
    assert provider._client.chat.completions.create.await_count == 1

    # Invalid Pydantic JSON raises LLM_INVALID_OUTPUT
    provider._client.chat.completions.create = AsyncMock(
        return_value=_make_completion('{"answer": "missing_count"}')
    )
    with pytest.raises(LLMProviderError) as e_invalid:
        await provider.generate(
            messages=[{"role": "user", "content": "bad json"}],
            response_schema=SampleSchema,
        )
    assert e_invalid.value.code == "LLM_INVALID_OUTPUT"
