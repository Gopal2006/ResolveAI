"""Centralized Groq LLM provider with retries, timeouts, Pydantic validation, and safe logging."""

import asyncio
import json
import logging
import random
import time
from typing import Any

from groq import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AsyncGroq,
    RateLimitError,
)
from pydantic import BaseModel, ValidationError

from app.ai.llm.base import LLMProvider, LLMProviderError, LLMResponse, TokenUsage
from app.ai.llm.registry import get_model_capabilities
from app.config import Settings, get_settings

logger = logging.getLogger(__name__)


class GroqLLMProvider(LLMProvider):
    """Groq API adapter implementing bounded retries, structured JSON, and telemetry."""

    provider_name = "groq"

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        if not self.settings.groq_api_key or self.settings.groq_api_key == "CHANGE_ME":
            self._client: AsyncGroq | None = None
        else:
            self._client = AsyncGroq(
                api_key=self.settings.groq_api_key,
                timeout=self.settings.groq_timeout_seconds,
            )

    def _build_response_format(
        self, response_schema: type[BaseModel] | None, model_id: str
    ) -> dict[str, Any] | None:
        if response_schema is None:
            return None
        caps = get_model_capabilities(model_id)
        if caps.supports_json_schema:
            return {
                "type": "json_schema",
                "json_schema": {
                    "name": response_schema.__name__,
                    "schema": response_schema.model_json_schema(),
                },
            }
        if caps.supports_json_object:
            return {"type": "json_object"}
        return None

    async def generate(
        self,
        *,
        messages: list[dict[str, str]],
        response_schema: type[BaseModel] | None = None,
        temperature: float = 0.1,
        max_tokens: int = 4096,
        model: str | None = None,
    ) -> LLMResponse:
        if self._client is None:
            raise LLMProviderError(
                "LLM_NOT_CONFIGURED",
                "Groq API key is not configured on the server.",
            )

        model_id = model or self.settings.groq_model
        caps = get_model_capabilities(model_id)
        capped_tokens = min(max_tokens, caps.max_output_tokens)
        response_format = self._build_response_format(response_schema, model_id)

        last_exc: Exception | None = None
        for attempt in range(self.settings.groq_max_retries):
            start = time.monotonic()
            try:
                kwargs: dict[str, Any] = {
                    "model": model_id,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": capped_tokens,
                }
                if response_format is not None:
                    kwargs["response_format"] = response_format

                completion = await self._client.chat.completions.create(**kwargs)
                latency_ms = int((time.monotonic() - start) * 1000)

                content = completion.choices[0].message.content or ""
                usage_raw = getattr(completion, "usage", None)
                usage = TokenUsage(
                    prompt_tokens=int(getattr(usage_raw, "prompt_tokens", 0) or 0),
                    completion_tokens=int(getattr(usage_raw, "completion_tokens", 0) or 0),
                    total_tokens=int(getattr(usage_raw, "total_tokens", 0) or 0),
                )

                parsed: BaseModel | None = None
                if response_schema is not None:
                    parsed = self._parse_and_validate(content, response_schema)

                logger.info(
                    "Groq completion succeeded model=%s latency_ms=%d total_tokens=%d",
                    model_id,
                    latency_ms,
                    usage.total_tokens,
                )
                return LLMResponse(
                    content=content,
                    parsed=parsed,
                    model=model_id,
                    provider=self.provider_name,
                    usage=usage,
                    latency_ms=latency_ms,
                )

            except RateLimitError as exc:
                last_exc = exc
                logger.warning("Groq rate limit hit attempt=%d model=%s", attempt + 1, model_id)
            except (APITimeoutError, APIConnectionError) as exc:
                last_exc = exc
                logger.warning(
                    "Groq transient network/timeout error=%s attempt=%d model=%s",
                    type(exc).__name__,
                    attempt + 1,
                    model_id,
                )
            except APIStatusError as exc:
                last_exc = exc
                status_code = getattr(exc, "status_code", 500)
                logger.warning(
                    "Groq API status error status=%s attempt=%d model=%s",
                    status_code,
                    attempt + 1,
                    model_id,
                )
                if status_code < 500 and status_code != 429:
                    raise LLMProviderError(
                        "LLM_REQUEST_REJECTED",
                        f"LLM provider rejected the request (status {status_code}).",
                    ) from exc
            except LLMProviderError:
                raise
            except Exception as exc:
                logger.warning("Groq unexpected failure=%s model=%s", type(exc).__name__, model_id)
                raise LLMProviderError(
                    "LLM_UNEXPECTED_ERROR",
                    "Failed to obtain a valid response from the AI model.",
                ) from exc

            if attempt < self.settings.groq_max_retries - 1:
                backoff = (2**attempt) + random.uniform(0.1, 0.6)
                await asyncio.sleep(backoff)

        logger.error(
            "Groq exhausted retries model=%s error=%s",
            model_id,
            type(last_exc).__name__ if last_exc else "Unknown",
        )
        raise LLMProviderError(
            "LLM_UNAVAILABLE",
            "The AI inference service is temporarily unavailable or rate-limited.",
        )

    def _parse_and_validate(
        self, raw_content: str, schema: type[BaseModel]
    ) -> BaseModel:
        cleaned = raw_content.strip()
        if cleaned.startswith("```"):
            lines = cleaned.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            cleaned = "\n".join(lines).strip()

        try:
            data = json.loads(cleaned)
            return schema.model_validate(data)
        except (json.JSONDecodeError, ValidationError) as exc:
            logger.warning("Groq output validation failed schema=%s", schema.__name__)
            raise LLMProviderError(
                "LLM_INVALID_OUTPUT",
                "AI model output did not conform to the expected structured format.",
            ) from exc
