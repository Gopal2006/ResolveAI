"""Grounded complaint & escalation draft generator."""

import json

from app.ai.llm import get_llm_provider
from app.ai.llm.base import LLMProvider
from app.models.analysis import AnalysisRun, Finding
from app.models.case import Case
from app.models.event import CaseEvent
from app.models.fact import ExtractedFact
from app.security.sanitization import sanitize_untrusted_text

DRAFT_SYSTEM_PROMPT = """You are ResolveAI's complaint drafting assistant for Indian consumers.

STRICT GROUNDING RULES:
1. Ground the draft ONLY in user-confirmed facts, user-confirmed timeline events, and verified analysis findings provided below.
2. NEVER invent dates, invoice numbers, amounts, promises, or legal citations.
3. For any essential detail that is unknown or unconfirmed, insert an explicit bracketed placeholder like [INSERT INVOICE NUMBER] or [CONFIRM PURCHASE DATE].
4. Use a respectful, factual, non-abusive tone matching the requested style.
5. Never claim guaranteed legal outcomes or present this draft as legal representation.
6. End with a clear review reminder: "[NOTE: Review and verify all dates, amounts, and recipient details before sending.]"
7. Return ONLY the plain-text draft body (no markdown JSON wrapper).
"""


async def generate_grounded_draft_body(
    *,
    case: Case,
    analysis: AnalysisRun,
    findings: list[Finding],
    facts: list[ExtractedFact],
    events: list[CaseEvent],
    draft_type: str,
    tone: str,
    language: str,
    llm: LLMProvider | None = None,
) -> str:
    """Generate an editable, evidence-grounded communication draft via Groq."""
    confirmed_facts = [
        {
            "field": f.field_key,
            "value": f.normalised_value if f.normalised_value is not None else f.raw_value,
        }
        for f in facts
        if f.review_status in {"confirmed", "corrected"}
    ]
    unconfirmed_fields = [
        f.field_key for f in facts if f.review_status == "unreviewed"
    ]
    timeline_summary = [
        {
            "date": e.event_at.date().isoformat() if e.event_at else "unknown",
            "actor": e.actor,
            "description": sanitize_untrusted_text(e.description),
        }
        for e in events
        if e.confirmation_status != "disputed"
    ]
    finding_summaries = [
        {
            "category": fn.category,
            "claim_type": fn.claim_type,
            "statement": fn.statement,
        }
        for fn in findings
        if fn.claim_type in {"document_fact", "legal_information", "inference"}
    ]

    context = {
        "draft_type": draft_type,
        "tone": tone,
        "language": language,
        "case": {
            "title": sanitize_untrusted_text(case.title),
            "product_or_service": sanitize_untrusted_text(case.product_or_service),
            "model_or_identifier": sanitize_untrusted_text(case.model_or_identifier or "[MODEL/SERIAL]"),
            "seller_name": sanitize_untrusted_text(case.seller_name or "[SELLER NAME]"),
            "manufacturer_name": sanitize_untrusted_text(case.manufacturer_name or "[MANUFACTURER]"),
            "purchase_date": case.purchase_date.isoformat() if case.purchase_date else "[PURCHASE DATE]",
            "requested_outcome": case.requested_outcome,
            "issue_summary": sanitize_untrusted_text(case.issue_summary),
        },
        "confirmed_facts": confirmed_facts,
        "unconfirmed_fields_requiring_placeholder": unconfirmed_fields,
        "timeline": timeline_summary,
        "analysis_summary": analysis.summary,
        "verified_findings": finding_summaries,
    }

    provider = llm or get_llm_provider()
    resp = await provider.generate(
        messages=[
            {"role": "system", "content": DRAFT_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"Generate a '{draft_type}' draft in tone '{tone}' (language '{language}') "
                    f"using ONLY the verified context below:\n\n"
                    f"{json.dumps(context, ensure_ascii=False, indent=2)}"
                ),
            },
        ],
        response_schema=None,
        temperature=0.2,
        max_tokens=2500,
    )
    return resp.content.strip()
