"""Deterministic post-generation citation and evidence validator."""

import uuid
from dataclasses import dataclass
from datetime import date

from pydantic import BaseModel, Field

from app.ai.rag.retriever import EvidenceRetrievalResult, LegalRetrievalResult
from app.knowledge.registry import is_version_effective_on
from app.models.legal_source import LegalSourceVersion


class RawLegalCitationInput(BaseModel):
    legal_chunk_id: str
    quoted_span: str = ""
    citation_role: str = "primary_authority"


class RawFindingOutput(BaseModel):
    category: str = "other"
    claim_type: str = "inference"
    statement: str = Field(min_length=3)
    uncertainty: str | None = None
    counterpoints: list[str] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)
    legal_citations: list[RawLegalCitationInput] = Field(default_factory=list)


class MissingInfoQuestion(BaseModel):
    question: str
    why_it_matters: str


class NextStepOption(BaseModel):
    step: str
    rationale: str


class CaseAnalysisLLMOutput(BaseModel):
    summary: str = Field(min_length=5)
    findings: list[RawFindingOutput] = Field(default_factory=list)
    missing_information: list[MissingInfoQuestion] = Field(default_factory=list)
    next_steps: list[NextStepOption] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


@dataclass(frozen=True)
class ValidatedCitationRecord:
    legal_source_version_id: uuid.UUID
    chunk_id: uuid.UUID
    quoted_span: str
    locator: dict
    citation_role: str
    verified: bool
    verification_note: str | None


@dataclass(frozen=True)
class ValidatedFindingRecord:
    category: str
    claim_type: str
    statement: str
    uncertainty: str | None
    counterpoints: list[str]
    evidence_refs: list[str]
    citations: list[ValidatedCitationRecord]
    rejected_citation_count: int


_ALLOWED_CLAIM_TYPES = frozenset(
    {"user_statement", "document_fact", "legal_information", "inference", "unknown"}
)


def validate_analysis_citations(
    *,
    llm_output: CaseAnalysisLLMOutput,
    retrieved_evidence: list[EvidenceRetrievalResult],
    retrieved_legal: list[LegalRetrievalResult],
    allowed_doc_version_ids: set[uuid.UUID],
    allowed_fact_ids: set[uuid.UUID],
    legal_versions_by_id: dict[uuid.UUID, LegalSourceVersion],
    case_id: uuid.UUID,
    reference_date: date | None = None,
) -> tuple[list[ValidatedFindingRecord], int]:
    """Deterministically validate every evidence and legal citation against retrieved context.

    Zero fabricated citations or cross-case references are allowed to pass.
    Returns (validated_findings, total_rejected_citations).
    """
    ref_date = reference_date or date.today()

    evidence_chunk_map: dict[str, EvidenceRetrievalResult] = {
        str(e.chunk_id): e for e in retrieved_evidence if e.case_id == case_id
    }
    valid_doc_ver_strs = {str(dv) for dv in allowed_doc_version_ids}
    valid_fact_strs = {str(fid) for fid in allowed_fact_ids}

    legal_chunk_map: dict[str, LegalRetrievalResult] = {
        str(lc.chunk_id): lc for lc in retrieved_legal
    }

    validated_findings: list[ValidatedFindingRecord] = []
    total_rejected = 0

    for finding in llm_output.findings:
        claim_type = (
            finding.claim_type if finding.claim_type in _ALLOWED_CLAIM_TYPES else "inference"
        )
        uncertainty = finding.uncertainty
        rejected_here = 0

        # 1. Validate evidence references (must belong to this case's retrieved/confirmed context)
        valid_ev_refs: list[str] = []
        for raw_ref in finding.evidence_refs:
            ref = raw_ref.strip()
            if (
                ref in evidence_chunk_map
                or ref in valid_doc_ver_strs
                or ref in valid_fact_strs
            ):
                if ref not in valid_ev_refs:
                    valid_ev_refs.append(ref)
            else:
                rejected_here += 1

        # 2. Validate legal citations against retrieved context + effective-date rules
        valid_citations: list[ValidatedCitationRecord] = []
        for cit in finding.legal_citations:
            chunk = legal_chunk_map.get(cit.legal_chunk_id.strip())
            if chunk is None:
                rejected_here += 1
                continue

            ver = legal_versions_by_id.get(chunk.source_version_id)
            if ver is None or not is_version_effective_on(ver, ref_date):
                rejected_here += 1
                continue

            quote = cit.quoted_span.strip()
            verification_note: str | None = None
            if not quote or quote.lower() not in chunk.text.lower():
                # Ground the quote directly to stored authoritative passage text
                quote = chunk.text[:280].strip()
                verification_note = "Normalized quote to verified passage excerpt."

            valid_citations.append(
                ValidatedCitationRecord(
                    legal_source_version_id=chunk.source_version_id,
                    chunk_id=chunk.chunk_id,
                    quoted_span=quote,
                    locator=chunk.locator,
                    citation_role=cit.citation_role,
                    verified=True,
                    verification_note=verification_note,
                )
            )

        # 3. Downgrade unsupported claims so ungrounded statements never masquerade as verified
        if claim_type == "legal_information" and not valid_citations:
            claim_type = "unknown"
            note = "No verified, currently effective official legal source in the retrieved context supports this claim."
            uncertainty = f"{uncertainty} {note}".strip() if uncertainty else note

        if claim_type == "document_fact" and not valid_ev_refs:
            claim_type = "unknown"
            note = "No verified case document reference could be linked to this factual statement."
            uncertainty = f"{uncertainty} {note}".strip() if uncertainty else note

        if rejected_here > 0:
            note = f"({rejected_here} unverified reference(s) removed by citation validator.)"
            uncertainty = f"{uncertainty} {note}".strip() if uncertainty else note
            total_rejected += rejected_here

        validated_findings.append(
            ValidatedFindingRecord(
                category=finding.category,
                claim_type=claim_type,
                statement=finding.statement,
                uncertainty=uncertainty,
                counterpoints=list(finding.counterpoints),
                evidence_refs=valid_ev_refs,
                citations=valid_citations,
                rejected_citation_count=rejected_here,
            )
        )

    return validated_findings, total_rejected
