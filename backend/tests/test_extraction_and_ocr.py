"""Focused tests for PDF/DOCX/EML/TXT extraction, OCR fallback, chunking, and pipeline edge cases."""

import io
from email.message import EmailMessage
from unittest.mock import patch

import docx
import pymupdf
import pytest
from PIL import Image
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.llm import set_llm_provider
from app.ai.llm.base import LLMProviderError
from app.document_processing.chunker import chunk_document_pages
from app.document_processing.docx_extractor import extract_docx_pages
from app.document_processing.ocr_processor import _run_ocr_sync
from app.document_processing.pdf_extractor import (
    ExtractedPageData,
    PDFExtractionError,
    extract_pdf_pages,
)
from app.document_processing.pipeline import process_document_version
from app.document_processing.text_extractor import extract_eml_pages, extract_plain_text_pages
from app.models.case import Case
from app.models.document import Document, DocumentChunk, DocumentPage, DocumentVersion
from app.models.user import User
from app.security.password import hash_password
from app.storage import get_storage_provider
from tests.conftest import FakeLLMProvider


def _make_multipage_pdf(page_texts: list[str], *, encrypt_password: str | None = None) -> bytes:
    doc = pymupdf.open()
    for text in page_texts:
        page = doc.new_page()
        if text:
            page.insert_text((72, 72), text)
    if encrypt_password:
        return doc.tobytes(
            encryption=pymupdf.PDF_ENCRYPT_AES_256,
            owner_pw=encrypt_password,
            user_pw=encrypt_password,
        )
    data = doc.tobytes()
    doc.close()
    return data


@pytest.mark.asyncio
async def test_multipage_pdf_encrypted_pdf_and_page_limit() -> None:
    pdf_bytes = _make_multipage_pdf(
        [
            "Page one text: Tax Invoice #INV-2026-001 issued on 14 March 2026.",
            "Page two text: Warranty terms and conditions for 12 months coverage.",
            "",  # blank/scanned-like page -> falls back to OCR branch
        ]
    )
    res = await extract_pdf_pages(pdf_bytes, max_pages=10)
    assert res.page_count == 3
    assert res.pages[0].page_number == 1
    assert res.pages[0].extraction_method == "pdf_text"
    assert "INV-2026-001" in res.pages[0].text
    assert res.pages[1].page_number == 2
    assert res.pages[1].extraction_method == "pdf_text"
    # Page 3 had <30 alnum chars so OCR fallback ran
    assert res.pages[2].page_number == 3
    assert res.pages[2].extraction_method == "ocr"

    # Page limit enforced
    with pytest.raises(PDFExtractionError) as e_limit:
        await extract_pdf_pages(pdf_bytes, max_pages=2)
    assert e_limit.value.code == "PDF_PAGE_LIMIT_EXCEEDED"

    # Password-protected PDF rejected cleanly
    encrypted = _make_multipage_pdf(["Secret invoice"], encrypt_password="secret123")
    with pytest.raises(PDFExtractionError) as e_pass:
        await extract_pdf_pages(encrypted, max_pages=10)
    assert e_pass.value.code == "PASSWORD_PROTECTED_PDF"


def test_ocr_processor_confidence_warnings_and_unavailable_handling() -> None:
    buf = io.BytesIO()
    Image.new("RGB", (40, 40), color=(255, 255, 255)).save(buf, format="PNG")
    img_bytes = buf.getvalue()

    # Low OCR confidence flagged
    with (
        patch("app.document_processing.ocr_processor.pytesseract.get_tesseract_version", return_value="5.3.0"),
        patch(
            "app.document_processing.ocr_processor.pytesseract.image_to_data",
            return_value={"conf": ["45", "50", "-1"]},
        ),
        patch(
            "app.document_processing.ocr_processor.pytesseract.image_to_string",
            return_value="Invoice 14-03-2026",
        ),
    ):
        res = _run_ocr_sync(img_bytes)
        assert res.text == "Invoice 14-03-2026"
        assert res.mean_confidence == 47.5
        assert "low_ocr_confidence" in res.warnings

    # Tesseract binary missing handled gracefully
    with patch(
        "app.document_processing.ocr_processor.pytesseract.get_tesseract_version",
        side_effect=RuntimeError("tesseract not installed"),
    ):
        unavailable = _run_ocr_sync(img_bytes)
        assert unavailable.text == ""
        assert unavailable.warnings == ["ocr_unavailable"]


@pytest.mark.asyncio
async def test_docx_tables_and_multipart_eml_extraction() -> None:
    # DOCX with paragraph + table
    d = docx.Document()
    d.add_paragraph("Warranty Certificate")
    table = d.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Model"
    table.cell(0, 1).text = "XPS 15"
    table.cell(1, 0).text = "Duration"
    table.cell(1, 1).text = "12 Months"
    buf = io.BytesIO()
    d.save(buf)

    docx_pages = await extract_docx_pages(buf.getvalue())
    assert len(docx_pages) == 1
    assert "Warranty Certificate" in docx_pages[0].text
    assert "Model | XPS 15" in docx_pages[0].text
    assert "Duration | 12 Months" in docx_pages[0].text

    # EML with HTML-only body + attachment ignored
    msg = EmailMessage()
    msg["Subject"] = "Service Ticket #ST-42"
    msg["From"] = "support@dell.example"
    msg["To"] = "buyer@example.com"
    msg["Date"] = "Mon, 15 Nov 2026 10:00:00 +0530"
    msg.set_content("<html><body><p>Claim <b>rejected</b> due to damage.</p></body></html>", subtype="html")
    msg.add_attachment(b"binarydata", maintype="application", subtype="octet-stream", filename="log.bin")

    eml_pages = extract_eml_pages(msg.as_bytes())
    assert "Subject: Service Ticket #ST-42" in eml_pages[0].text
    assert "Claim rejected due to damage." in eml_pages[0].text
    assert "binarydata" not in eml_pages[0].text

    # Plain text fallback decoding
    txt_pages = extract_plain_text_pages("Invoice ₹50,000".encode())
    assert "₹50,000" in txt_pages[0].text


def test_structure_aware_document_chunking_preserves_pages_and_spans() -> None:
    pages = [
        ExtractedPageData(
            page_number=1,
            text=("Paragraph one.\n\n" + ("A" * 1500) + "\n\n" + ("B" * 1500)),
            extraction_method="pdf_text",
            quality_metadata={},
        ),
        ExtractedPageData(
            page_number=2,
            text="Page two single concise paragraph.",
            extraction_method="pdf_text",
            quality_metadata={},
        ),
    ]
    chunks = chunk_document_pages(pages, max_chars=1200, overlap_chars=150)
    assert len(chunks) >= 3
    p1_chunks = [c for c in chunks if c.page_number == 1]
    p2_chunks = [c for c in chunks if c.page_number == 2]
    assert len(p1_chunks) >= 2
    assert len(p2_chunks) == 1
    assert p2_chunks[0].locator["page"] == 2
    assert p2_chunks[0].locator["char_start"] == 0


@pytest.mark.asyncio
async def test_extraction_pipeline_idempotency_and_llm_failure_resilience(
    db_session: AsyncSession, local_storage
) -> None:
    user = User(
        email="pipe@example.com",
        display_name="Pipe User",
        password_hash=hash_password("Pass1234"),
    )
    db_session.add(user)
    await db_session.flush()
    case = Case(
        owner_user_id=user.id,
        title="Pipeline test",
        category="electronics",
        product_or_service="Laptop",
        issue_summary="Testing extraction idempotency and resilience.",
        requested_outcome="refund",
    )
    db_session.add(case)
    await db_session.flush()

    pdf_bytes = _make_multipage_pdf(["Invoice #99 dated 14-03-2026 for Laptop Rs. 80,000."])
    storage_key = f"cases/{case.id}/doc1/invoice.pdf"
    await get_storage_provider().put_object(storage_key, pdf_bytes, "application/pdf")

    doc = Document(
        case_id=case.id,
        uploaded_by_user_id=user.id,
        original_filename="invoice.pdf",
        declared_media_type="application/pdf",
        detected_media_type="application/pdf",
        size_bytes=len(pdf_bytes),
        storage_key=storage_key,
        status="accepted",
    )
    db_session.add(doc)
    await db_session.flush()
    ver = DocumentVersion(
        document_id=doc.id,
        version_number=1,
        storage_key=storage_key,
        extraction_status="pending",
    )
    db_session.add(ver)
    await db_session.commit()

    # Even if LLM fails during fact extraction, document text/chunks must still succeed
    class BrokenLLM(FakeLLMProvider):
        async def generate(self, **kwargs):
            raise LLMProviderError("LLM_UNAVAILABLE", "Down")

    set_llm_provider(BrokenLLM())
    await process_document_version(db_session, document_version_id=ver.id)
    await db_session.refresh(doc)
    await db_session.refresh(ver)
    assert doc.status == "ready"
    assert ver.extraction_status == "succeeded"

    page_count_1 = (
        await db_session.execute(
            select(func.count()).select_from(DocumentPage).where(DocumentPage.document_version_id == ver.id)
        )
    ).scalar_one()
    chunk_count_1 = (
        await db_session.execute(
            select(func.count()).select_from(DocumentChunk).where(DocumentChunk.document_version_id == ver.id)
        )
    ).scalar_one()
    assert page_count_1 == 1
    assert chunk_count_1 >= 1

    # Re-running process_document_version is idempotent — no duplicate pages or chunks
    await process_document_version(db_session, document_version_id=ver.id)
    page_count_2 = (
        await db_session.execute(
            select(func.count()).select_from(DocumentPage).where(DocumentPage.document_version_id == ver.id)
        )
    ).scalar_one()
    chunk_count_2 = (
        await db_session.execute(
            select(func.count()).select_from(DocumentChunk).where(DocumentChunk.document_version_id == ver.id)
        )
    ).scalar_one()
    assert page_count_2 == page_count_1
    assert chunk_count_2 == chunk_count_1
