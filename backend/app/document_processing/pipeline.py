"""End-to-end document extraction, chunking, embedding, and fact-extraction pipeline."""

import logging
import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.embeddings import get_embedding_provider
from app.ai.extraction.fact_extractor import extract_facts_and_events
from app.config import get_settings
from app.document_processing.chunker import chunk_document_pages
from app.document_processing.docx_extractor import extract_docx_pages
from app.document_processing.ocr_processor import extract_text_from_image_bytes
from app.document_processing.pdf_extractor import (
    ExtractedPageData,
    PDFExtractionError,
    extract_pdf_pages,
)
from app.document_processing.text_extractor import (
    extract_eml_pages,
    extract_plain_text_pages,
)
from app.models.document import Document, DocumentChunk, DocumentPage, DocumentVersion
from app.models.event import CaseEvent, EvidenceLink
from app.models.fact import ExtractedFact
from app.storage import get_storage_provider

logger = logging.getLogger(__name__)


def _parse_iso_date(date_str: str | None) -> datetime | None:
    if not date_str:
        return None
    cleaned = date_str.strip()
    for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            dt = datetime.strptime(cleaned[:19], fmt)
            return dt.replace(tzinfo=UTC)
        except ValueError:
            continue
    return None


async def process_document_version(
    db: AsyncSession, *, document_version_id: uuid.UUID
) -> None:
    """Extract text, generate chunks/embeddings, and extract candidate facts/events."""
    settings = get_settings()
    storage = get_storage_provider()
    embedder = get_embedding_provider()

    version = (
        await db.execute(
            select(DocumentVersion).where(DocumentVersion.id == document_version_id)
        )
    ).scalar_one_or_none()
    if version is None:
        return

    doc = (
        await db.execute(select(Document).where(Document.id == version.document_id))
    ).scalar_one_or_none()
    if doc is None or doc.deleted_at is not None:
        return

    # Idempotency guard: if already succeeded, do not re-process
    if version.extraction_status == "succeeded":
        return

    doc.status = "processing"
    version.extraction_status = "running"
    await db.commit()

    try:
        raw_bytes = await storage.get_object(version.storage_key)
        media_type = doc.detected_media_type or doc.declared_media_type
        pages: list[ExtractedPageData] = []
        tool_name = "unknown"
        tool_version = "1.0"

        if media_type == "application/pdf":
            pdf_res = await extract_pdf_pages(raw_bytes, max_pages=settings.max_pdf_pages)
            pages = pdf_res.pages
            tool_name = pdf_res.tool_name
            tool_version = pdf_res.tool_version
        elif media_type in {"image/jpeg", "image/png"}:
            ocr_res = await extract_text_from_image_bytes(raw_bytes)
            tool_name = "tesseract"
            tool_version = ocr_res.tool_version
            pages = [
                ExtractedPageData(
                    page_number=1,
                    text=ocr_res.text,
                    extraction_method="ocr",
                    quality_metadata={
                        "char_count": len(ocr_res.text),
                        "ocr_mean_confidence": ocr_res.mean_confidence,
                        "warnings": ocr_res.warnings,
                    },
                )
            ]
        elif media_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
            pages = await extract_docx_pages(raw_bytes)
            tool_name = "python-docx"
        elif media_type == "message/rfc822":
            pages = extract_eml_pages(raw_bytes)
            tool_name = "email-stdlib"
        elif media_type == "text/plain":
            pages = extract_plain_text_pages(raw_bytes)
            tool_name = "plain-text"
        else:
            raise PDFExtractionError("UNSUPPORTED_MEDIA_TYPE", f"Unsupported media type {media_type}")

        # Persist pages
        page_method_map: dict[int, str] = {}
        for p in pages:
            page_method_map[p.page_number] = p.extraction_method
            db.add(
                DocumentPage(
                    document_version_id=version.id,
                    page_number=p.page_number,
                    extracted_text=p.text,
                    extraction_method=p.extraction_method,
                    quality_metadata=p.quality_metadata,
                )
            )

        # Chunk & embed document text for case-evidence hybrid retrieval
        chunks = chunk_document_pages(pages)
        embeddings: list[list[float]] = []
        if chunks:
            embeddings = await embedder.embed_texts([c.text for c in chunks])

        is_postgres = db.bind is not None and db.bind.dialect.name == "postgresql"
        for idx, chunk in enumerate(chunks):
            vec = embeddings[idx] if idx < len(embeddings) else None
            db_chunk = DocumentChunk(
                case_id=doc.case_id,
                document_version_id=version.id,
                page_number=chunk.page_number,
                chunk_index=chunk.chunk_index,
                text=chunk.text,
                token_count=chunk.token_count,
                locator=chunk.locator,
                embedding_model=embedder.model_name,
                embedding=vec,
                text_search_document=func.to_tsvector("english", chunk.text) if is_postgres else chunk.text,
            )
            db.add(db_chunk)

        # Structured LLM fact & event extraction (every fact starts as unreviewed)
        extracted = await extract_facts_and_events(
            filename=doc.original_filename,
            pages=pages,
        )

        for fact_item in extracted.facts:
            page_num = fact_item.page
            method = page_method_map.get(page_num, tool_name)
            span_start = None
            span_end = None
            matching_page = next((p for p in pages if p.page_number == page_num), None)
            if matching_page and fact_item.quote:
                idx_pos = matching_page.text.find(fact_item.quote)
                if idx_pos >= 0:
                    span_start = idx_pos
                    span_end = idx_pos + len(fact_item.quote)

            location: dict[str, object] = {"page": page_num}
            if span_start is not None and span_end is not None:
                location["span"] = [span_start, span_end]

            # Lower confidence signal for OCR-derived facts unless verified
            conf = fact_item.confidence
            if method == "ocr" and conf is not None:
                conf = min(conf, 0.85)

            fact = ExtractedFact(
                case_id=doc.case_id,
                document_version_id=version.id,
                field_key=fact_item.field_key,
                raw_value=fact_item.raw_value,
                normalised_value=fact_item.normalised_value,
                source_location=location,
                extraction_method=method,
                extraction_confidence=conf,
                review_status="unreviewed",
            )
            db.add(fact)
            await db.flush()
            db.add(
                EvidenceLink(
                    case_id=doc.case_id,
                    target_type="extracted_fact",
                    target_id=fact.id,
                    document_version_id=version.id,
                    location=location,
                    relationship_type="derived_from",
                )
            )

        for evt_item in extracted.events:
            parsed_dt = _parse_iso_date(evt_item.event_date)
            precision = evt_item.date_precision
            if parsed_dt is None:
                precision = "unknown"
            evt_loc = {"page": evt_item.page}
            event = CaseEvent(
                case_id=doc.case_id,
                event_type=evt_item.event_type,
                event_at=parsed_dt,
                event_date_precision=precision,
                actor=evt_item.actor,
                description=evt_item.description,
                origin="extracted",
                confirmation_status="unreviewed",
                source_document_version_id=version.id,
                source_location=evt_loc,
            )
            db.add(event)
            await db.flush()
            db.add(
                EvidenceLink(
                    case_id=doc.case_id,
                    target_type="case_event",
                    target_id=event.id,
                    document_version_id=version.id,
                    location=evt_loc,
                    relationship_type="derived_from",
                )
            )

        version.extraction_status = "succeeded"
        version.extraction_tool = tool_name
        version.extraction_tool_version = tool_version
        version.page_count = len(pages)
        doc.status = "ready"
        doc.error_code = None
        await db.commit()

    except PDFExtractionError as exc:
        await db.rollback()
        version.extraction_status = "failed"
        version.error_message = exc.message
        doc.status = "failed"
        doc.error_code = exc.code
        await db.commit()
    except Exception as exc:
        await db.rollback()
        logger.exception("Document extraction failed doc_version=%s err=%s", version.id, type(exc).__name__)
        version.extraction_status = "failed"
        version.error_message = "Document processing failed unexpectedly."
        doc.status = "failed"
        doc.error_code = "EXTRACTION_FAILED"
        await db.commit()
