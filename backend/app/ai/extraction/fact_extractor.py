"""Structured LLM fact & event extraction with Pydantic validation."""

import logging

from pydantic import BaseModel, Field

from app.ai.extraction.prompts import (
    FACT_EXTRACTION_SYSTEM_PROMPT,
    build_fact_extraction_user_prompt,
)
from app.ai.llm import get_llm_provider
from app.ai.llm.base import LLMProvider, LLMProviderError
from app.document_processing.pdf_extractor import ExtractedPageData
from app.security.sanitization import wrap_untrusted_evidence

logger = logging.getLogger(__name__)


class ExtractedFactItem(BaseModel):
    field_key: str = Field(min_length=1, max_length=128)
    raw_value: str | int | float
    normalised_value: str | int | float | None = None
    page: int = Field(default=1, ge=1)
    quote: str = ""
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)


class ExtractedEventItem(BaseModel):
    event_type: str = "other"
    event_date: str | None = None
    date_precision: str = "date_only"
    actor: str = "unknown"
    description: str = Field(min_length=3, max_length=1000)
    page: int = Field(default=1, ge=1)


class DocumentExtractionLLMOutput(BaseModel):
    facts: list[ExtractedFactItem] = Field(default_factory=list)
    events: list[ExtractedEventItem] = Field(default_factory=list)


async def extract_facts_and_events(
    *,
    filename: str,
    pages: list[ExtractedPageData],
    llm: LLMProvider | None = None,
) -> DocumentExtractionLLMOutput:
    """Run LLM extraction over extracted document pages without sending raw secrets."""
    non_empty_pages = [p for p in pages if p.text.strip()]
    if not non_empty_pages:
        return DocumentExtractionLLMOutput()

    # Cap context length to protect token budget while keeping page markers
    rendered_pages: list[str] = []
    total_chars = 0
    for page in non_empty_pages:
        snippet = page.text[:8000]
        wrapped = wrap_untrusted_evidence(f"{filename}#page={page.page_number}", snippet)
        if total_chars + len(wrapped) > 28000:
            break
        rendered_pages.append(wrapped)
        total_chars += len(wrapped)

    provider = llm or get_llm_provider()
    messages = [
        {"role": "system", "content": FACT_EXTRACTION_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": build_fact_extraction_user_prompt(
                filename=filename,
                pages_block="\n\n".join(rendered_pages),
            ),
        },
    ]

    try:
        resp = await provider.generate(
            messages=messages,
            response_schema=DocumentExtractionLLMOutput,
            temperature=0.0,
            max_tokens=3000,
        )
        if isinstance(resp.parsed, DocumentExtractionLLMOutput):
            return resp.parsed
        return DocumentExtractionLLMOutput()
    except LLMProviderError as exc:
        logger.warning("Fact extraction skipped/failed gracefully code=%s", exc.code)
        return DocumentExtractionLLMOutput()
