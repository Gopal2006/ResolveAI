"""Abstract LLM provider interface."""

from abc import ABC, abstractmethod
from dataclasses import dataclass

from pydantic import BaseModel


@dataclass(frozen=True)
class TokenUsage:
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


@dataclass(frozen=True)
class LLMResponse:
    content: str
    parsed: BaseModel | None
    model: str
    provider: str
    usage: TokenUsage
    latency_ms: int


class LLMProviderError(Exception):
    """Raised when an LLM provider fails after retries or returns invalid output."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class LLMProvider(ABC):
    """Vendor-neutral LLM interface."""

    provider_name: str = "abstract"

    @abstractmethod
    async def generate(
        self,
        *,
        messages: list[dict[str, str]],
        response_schema: type[BaseModel] | None = None,
        temperature: float = 0.1,
        max_tokens: int = 4096,
        model: str | None = None,
    ) -> LLMResponse:
        """Generate a completion, optionally validated against a Pydantic schema."""
