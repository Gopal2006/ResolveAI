"""Hybrid retrieval (pgvector semantic + PostgreSQL FTS + RRF) with strict isolation."""

import math
import re
import uuid
from dataclasses import dataclass
from datetime import date

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.embeddings import get_embedding_provider
from app.ai.embeddings.base import EmbeddingProvider
from app.models.case import Case
from app.models.document import Document, DocumentChunk, DocumentVersion
from app.models.legal_source import LegalSource, LegalSourceChunk, LegalSourceVersion

_TOKEN_RE = re.compile(r"[a-z0-9]+")


@dataclass(frozen=True)
class LegalRetrievalResult:
    chunk_id: uuid.UUID
    source_id: uuid.UUID
    source_version_id: uuid.UUID
    canonical_title: str
    source_type: str
    issuing_authority: str
    canonical_url: str
    document_identifier: str
    version_label: str
    effective_from: date | None
    effective_to: date | None
    version_status: str
    section_number: str | None
    heading: str | None
    locator: dict
    text: str
    semantic_score: float
    keyword_score: float
    rrf_score: float


@dataclass(frozen=True)
class EvidenceRetrievalResult:
    chunk_id: uuid.UUID
    case_id: uuid.UUID
    document_id: uuid.UUID
    document_version_id: uuid.UUID
    original_filename: str
    page_number: int
    locator: dict
    text: str
    semantic_score: float
    keyword_score: float
    rrf_score: float


def _cosine_similarity(a: list[float] | None, b: list[float]) -> float:
    if not a or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return max(0.0, dot / (na * nb))


def _lexical_overlap_score(query: str, text: str) -> float:
    q_tokens = set(_TOKEN_RE.findall(query.lower()))
    if not q_tokens:
        return 0.0
    t_tokens = set(_TOKEN_RE.findall(text.lower()))
    overlap = len(q_tokens & t_tokens)
    return overlap / len(q_tokens)


def _rrf(ranks: list[int], k: int = 60) -> float:
    return sum(1.0 / (k + r) for r in ranks if r > 0)


async def retrieve_legal_chunks(
    db: AsyncSession,
    *,
    query: str,
    effective_on: date | None = None,
    source_types: list[str] | None = None,
    section_filter: str | None = None,
    top_k: int = 8,
    embedder: EmbeddingProvider | None = None,
) -> list[LegalRetrievalResult]:
    """Hybrid search over approved, effective-date-valid Indian legal sources."""
    ref_date = effective_on or date.today()
    provider = embedder or get_embedding_provider()
    query_vec = await provider.embed_query(query)

    conditions = [
        LegalSource.review_status == "approved",
        LegalSourceVersion.status == "current",
        or_(LegalSourceVersion.effective_from.is_(None), LegalSourceVersion.effective_from <= ref_date),
        or_(LegalSourceVersion.effective_to.is_(None), LegalSourceVersion.effective_to >= ref_date),
    ]
    if source_types:
        conditions.append(LegalSource.source_type.in_(source_types))
    if section_filter:
        conditions.append(LegalSourceChunk.section_number.ilike(f"%{section_filter}%"))

    is_postgres = db.bind is not None and db.bind.dialect.name == "postgresql"

    if is_postgres:
        # Semantic top candidates via pgvector cosine distance
        dist_expr = LegalSourceChunk.embedding.cosine_distance(query_vec)
        sem_stmt = (
            select(
                LegalSourceChunk,
                LegalSourceVersion,
                LegalSource,
                (1.0 - dist_expr).label("sem_score"),
            )
            .join(LegalSourceVersion, LegalSourceChunk.source_version_id == LegalSourceVersion.id)
            .join(LegalSource, LegalSourceVersion.legal_source_id == LegalSource.id)
            .where(*conditions, LegalSourceChunk.embedding.is_not(None))
            .order_by(dist_expr.asc())
            .limit(top_k * 3)
        )
        sem_rows = (await db.execute(sem_stmt)).all()

        # Keyword top candidates via PostgreSQL full-text search
        ts_query = func.plainto_tsquery("english", query)
        ts_rank = func.ts_rank_cd(LegalSourceChunk.text_search_document, ts_query)
        kw_stmt = (
            select(
                LegalSourceChunk,
                LegalSourceVersion,
                LegalSource,
                ts_rank.label("kw_score"),
            )
            .join(LegalSourceVersion, LegalSourceChunk.source_version_id == LegalSourceVersion.id)
            .join(LegalSource, LegalSourceVersion.legal_source_id == LegalSource.id)
            .where(*conditions, LegalSourceChunk.text_search_document.op("@@")(ts_query))
            .order_by(ts_rank.desc())
            .limit(top_k * 3)
        )
        kw_rows = (await db.execute(kw_stmt)).all()

        candidates: dict[uuid.UUID, tuple[LegalSourceChunk, LegalSourceVersion, LegalSource]] = {}
        sem_ranks: dict[uuid.UUID, int] = {}
        sem_scores: dict[uuid.UUID, float] = {}
        for idx, (chunk, ver, src, score) in enumerate(sem_rows, start=1):
            candidates[chunk.id] = (chunk, ver, src)
            sem_ranks[chunk.id] = idx
            sem_scores[chunk.id] = float(score or 0.0)

        kw_ranks: dict[uuid.UUID, int] = {}
        kw_scores: dict[uuid.UUID, float] = {}
        for idx, (chunk, ver, src, score) in enumerate(kw_rows, start=1):
            candidates[chunk.id] = (chunk, ver, src)
            kw_ranks[chunk.id] = idx
            kw_scores[chunk.id] = float(score or 0.0)

        results: list[LegalRetrievalResult] = []
        for cid, (chunk, ver, src) in candidates.items():
            rrf_val = _rrf([sem_ranks.get(cid, 0), kw_ranks.get(cid, 0)])
            results.append(
                LegalRetrievalResult(
                    chunk_id=chunk.id,
                    source_id=src.id,
                    source_version_id=ver.id,
                    canonical_title=src.canonical_title,
                    source_type=src.source_type,
                    issuing_authority=src.issuing_authority,
                    canonical_url=src.canonical_url,
                    document_identifier=src.document_identifier,
                    version_label=ver.version_label,
                    effective_from=ver.effective_from,
                    effective_to=ver.effective_to,
                    version_status=ver.status,
                    section_number=chunk.section_number,
                    heading=chunk.heading,
                    locator=chunk.locator,
                    text=chunk.text,
                    semantic_score=sem_scores.get(cid, 0.0),
                    keyword_score=kw_scores.get(cid, 0.0),
                    rrf_score=rrf_val,
                )
            )
        results.sort(key=lambda r: r.rrf_score, reverse=True)
        return results[:top_k]

    # Dialect-neutral fallback (SQLite tests)
    stmt = (
        select(LegalSourceChunk, LegalSourceVersion, LegalSource)
        .join(LegalSourceVersion, LegalSourceChunk.source_version_id == LegalSourceVersion.id)
        .join(LegalSource, LegalSourceVersion.legal_source_id == LegalSource.id)
        .where(*conditions)
    )
    rows = (await db.execute(stmt)).all()
    if not rows:
        return []

    scored = []
    for chunk, ver, src in rows:
        sem = _cosine_similarity(chunk.embedding, query_vec)
        kw = _lexical_overlap_score(query, f"{chunk.section_number or ''} {chunk.heading or ''} {chunk.text}")
        scored.append((chunk, ver, src, sem, kw))

    by_sem = sorted(scored, key=lambda x: x[3], reverse=True)
    by_kw = sorted(scored, key=lambda x: x[4], reverse=True)
    sem_rank_map = {item[0].id: idx for idx, item in enumerate(by_sem, start=1)}
    kw_rank_map = {item[0].id: idx for idx, item in enumerate(by_kw, start=1) if item[4] > 0}

    results = []
    for chunk, ver, src, sem, kw in scored:
        rrf_val = _rrf([sem_rank_map.get(chunk.id, 0), kw_rank_map.get(chunk.id, 0)])
        results.append(
            LegalRetrievalResult(
                chunk_id=chunk.id,
                source_id=src.id,
                source_version_id=ver.id,
                canonical_title=src.canonical_title,
                source_type=src.source_type,
                issuing_authority=src.issuing_authority,
                canonical_url=src.canonical_url,
                document_identifier=src.document_identifier,
                version_label=ver.version_label,
                effective_from=ver.effective_from,
                effective_to=ver.effective_to,
                version_status=ver.status,
                section_number=chunk.section_number,
                heading=chunk.heading,
                locator=chunk.locator,
                text=chunk.text,
                semantic_score=sem,
                keyword_score=kw,
                rrf_score=rrf_val,
            )
        )
    results.sort(key=lambda r: r.rrf_score, reverse=True)
    return results[:top_k]


async def retrieve_evidence_chunks(
    db: AsyncSession,
    *,
    query: str,
    case_id: uuid.UUID,
    user_id: uuid.UUID,
    top_k: int = 8,
    embedder: EmbeddingProvider | None = None,
) -> list[EvidenceRetrievalResult]:
    """Hybrid search strictly scoped to an authorized user's case evidence."""
    # Enforce case ownership BEFORE any retrieval query
    case_check = await db.execute(
        select(Case.id).where(
            Case.id == case_id,
            Case.owner_user_id == user_id,
            Case.deleted_at.is_(None),
        )
    )
    if case_check.scalar_one_or_none() is None:
        return []

    provider = embedder or get_embedding_provider()
    query_vec = await provider.embed_query(query)

    base_conditions = [
        DocumentChunk.case_id == case_id,
        Document.case_id == case_id,
        Document.deleted_at.is_(None),
    ]

    is_postgres = db.bind is not None and db.bind.dialect.name == "postgresql"
    if is_postgres:
        dist_expr = DocumentChunk.embedding.cosine_distance(query_vec)
        sem_stmt = (
            select(DocumentChunk, Document, (1.0 - dist_expr).label("sem_score"))
            .join(DocumentVersion, DocumentChunk.document_version_id == DocumentVersion.id)
            .join(Document, DocumentVersion.document_id == Document.id)
            .where(*base_conditions, DocumentChunk.embedding.is_not(None))
            .order_by(dist_expr.asc())
            .limit(top_k * 3)
        )
        sem_rows = (await db.execute(sem_stmt)).all()

        ts_query = func.plainto_tsquery("english", query)
        ts_rank = func.ts_rank_cd(DocumentChunk.text_search_document, ts_query)
        kw_stmt = (
            select(DocumentChunk, Document, ts_rank.label("kw_score"))
            .join(DocumentVersion, DocumentChunk.document_version_id == DocumentVersion.id)
            .join(Document, DocumentVersion.document_id == Document.id)
            .where(*base_conditions, DocumentChunk.text_search_document.op("@@")(ts_query))
            .order_by(ts_rank.desc())
            .limit(top_k * 3)
        )
        kw_rows = (await db.execute(kw_stmt)).all()

        candidates: dict[uuid.UUID, tuple[DocumentChunk, Document]] = {}
        sem_ranks: dict[uuid.UUID, int] = {}
        sem_scores: dict[uuid.UUID, float] = {}
        for idx, (chunk, doc, score) in enumerate(sem_rows, start=1):
            candidates[chunk.id] = (chunk, doc)
            sem_ranks[chunk.id] = idx
            sem_scores[chunk.id] = float(score or 0.0)

        kw_ranks: dict[uuid.UUID, int] = {}
        kw_scores: dict[uuid.UUID, float] = {}
        for idx, (chunk, doc, score) in enumerate(kw_rows, start=1):
            candidates[chunk.id] = (chunk, doc)
            kw_ranks[chunk.id] = idx
            kw_scores[chunk.id] = float(score or 0.0)

        results: list[EvidenceRetrievalResult] = []
        for cid, (chunk, doc) in candidates.items():
            results.append(
                EvidenceRetrievalResult(
                    chunk_id=chunk.id,
                    case_id=chunk.case_id,
                    document_id=doc.id,
                    document_version_id=chunk.document_version_id,
                    original_filename=doc.original_filename,
                    page_number=chunk.page_number,
                    locator=chunk.locator,
                    text=chunk.text,
                    semantic_score=sem_scores.get(cid, 0.0),
                    keyword_score=kw_scores.get(cid, 0.0),
                    rrf_score=_rrf([sem_ranks.get(cid, 0), kw_ranks.get(cid, 0)]),
                )
            )
        results.sort(key=lambda r: r.rrf_score, reverse=True)
        return results[:top_k]

    stmt = (
        select(DocumentChunk, Document)
        .join(DocumentVersion, DocumentChunk.document_version_id == DocumentVersion.id)
        .join(Document, DocumentVersion.document_id == Document.id)
        .where(*base_conditions)
    )
    rows = (await db.execute(stmt)).all()
    if not rows:
        return []

    scored = []
    for chunk, doc in rows:
        sem = _cosine_similarity(chunk.embedding, query_vec)
        kw = _lexical_overlap_score(query, chunk.text)
        scored.append((chunk, doc, sem, kw))

    by_sem = sorted(scored, key=lambda x: x[2], reverse=True)
    by_kw = sorted(scored, key=lambda x: x[3], reverse=True)
    sem_rank_map = {item[0].id: idx for idx, item in enumerate(by_sem, start=1)}
    kw_rank_map = {item[0].id: idx for idx, item in enumerate(by_kw, start=1) if item[3] > 0}

    results = []
    for chunk, doc, sem, kw in scored:
        results.append(
            EvidenceRetrievalResult(
                chunk_id=chunk.id,
                case_id=chunk.case_id,
                document_id=doc.id,
                document_version_id=chunk.document_version_id,
                original_filename=doc.original_filename,
                page_number=chunk.page_number,
                locator=chunk.locator,
                text=chunk.text,
                semantic_score=sem,
                keyword_score=kw,
                rrf_score=_rrf([sem_rank_map.get(chunk.id, 0), kw_rank_map.get(chunk.id, 0)]),
            )
        )
    results.sort(key=lambda r: r.rrf_score, reverse=True)
    return results[:top_k]
