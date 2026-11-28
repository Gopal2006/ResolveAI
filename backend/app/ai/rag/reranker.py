"""Source-diversity reranker for retrieved evidence and legal chunks."""

import uuid
from collections import defaultdict

from app.ai.rag.retriever import EvidenceRetrievalResult, LegalRetrievalResult


def rerank_legal_results(
    results: list[LegalRetrievalResult],
    *,
    max_total: int = 8,
    max_per_source: int = 3,
) -> list[LegalRetrievalResult]:
    """Deduplicate and enforce diversity across legal sources."""
    seen_chunks: set[uuid.UUID] = set()
    per_source_counts: dict[uuid.UUID, int] = defaultdict(int)
    selected: list[LegalRetrievalResult] = []

    for item in sorted(results, key=lambda r: r.rrf_score, reverse=True):
        if item.chunk_id in seen_chunks:
            continue
        if per_source_counts[item.source_id] >= max_per_source:
            continue
        seen_chunks.add(item.chunk_id)
        per_source_counts[item.source_id] += 1
        selected.append(item)
        if len(selected) >= max_total:
            break
    return selected


def rerank_evidence_results(
    results: list[EvidenceRetrievalResult],
    *,
    max_total: int = 10,
    max_per_document: int = 4,
) -> list[EvidenceRetrievalResult]:
    """Deduplicate and enforce diversity across uploaded case documents."""
    seen_chunks: set[uuid.UUID] = set()
    per_doc_counts: dict[uuid.UUID, int] = defaultdict(int)
    selected: list[EvidenceRetrievalResult] = []

    for item in sorted(results, key=lambda r: r.rrf_score, reverse=True):
        if item.chunk_id in seen_chunks:
            continue
        if per_doc_counts[item.document_id] >= max_per_document:
            continue
        seen_chunks.add(item.chunk_id)
        per_doc_counts[item.document_id] += 1
        selected.append(item)
        if len(selected) >= max_total:
            break
    return selected
