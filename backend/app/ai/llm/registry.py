"""Groq model capability registry — never assume capabilities unverified."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ModelCapabilities:
    model_id: str
    supports_json_object: bool
    supports_json_schema: bool
    max_context_tokens: int
    max_output_tokens: int


MODEL_REGISTRY: dict[str, ModelCapabilities] = {
    "llama-3.3-70b-versatile": ModelCapabilities(
        model_id="llama-3.3-70b-versatile",
        supports_json_object=True,
        supports_json_schema=False,
        max_context_tokens=128_000,
        max_output_tokens=32_768,
    ),
    "llama-3.1-70b-versatile": ModelCapabilities(
        model_id="llama-3.1-70b-versatile",
        supports_json_object=True,
        supports_json_schema=False,
        max_context_tokens=128_000,
        max_output_tokens=8_192,
    ),
    "llama-3.1-8b-instant": ModelCapabilities(
        model_id="llama-3.1-8b-instant",
        supports_json_object=True,
        supports_json_schema=False,
        max_context_tokens=128_000,
        max_output_tokens=8_192,
    ),
    "meta-llama/llama-4-scout-17b-16e-instruct": ModelCapabilities(
        model_id="meta-llama/llama-4-scout-17b-16e-instruct",
        supports_json_object=True,
        supports_json_schema=True,
        max_context_tokens=128_000,
        max_output_tokens=8_192,
    ),
    "openai/gpt-oss-120b": ModelCapabilities(
        model_id="openai/gpt-oss-120b",
        supports_json_object=True,
        supports_json_schema=True,
        max_context_tokens=128_000,
        max_output_tokens=16_384,
    ),
}


def get_model_capabilities(model_id: str) -> ModelCapabilities:
    """Return known capabilities for a Groq model, defaulting conservatively."""
    return MODEL_REGISTRY.get(
        model_id,
        ModelCapabilities(
            model_id=model_id,
            supports_json_object=True,
            supports_json_schema=False,
            max_context_tokens=32_768,
            max_output_tokens=4_096,
        ),
    )
