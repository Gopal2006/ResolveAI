"""Tests for document upload, signature validation, PDF/DOCX/EML extraction, and failures."""

import io
import uuid
from email.message import EmailMessage

import docx
import pymupdf
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.extraction.fact_extractor import (
    DocumentExtractionLLMOutput,
    ExtractedEventItem,
    ExtractedFactItem,
)
from app.ai.llm import set_llm_provider
from app.ai.llm.base import LLMResponse, TokenUsage
from app.document_processing.pipeline import process_document_version
from app.models.document import DocumentVersion
from tests.conftest import FakeLLMProvider, register_and_login


def _make_pdf_bytes(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def _make_docx_bytes(text: str) -> bytes:
    d = docx.Document()
    d.add_paragraph(text)
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


def _make_eml_bytes(subject: str, body: str) -> bytes:
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = "support@example.com"
    msg["To"] = "consumer@example.com"
    msg.set_content(body)
    return msg.as_bytes()


@pytest.mark.asyncio
async def test_document_upload_validation_and_extraction(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    def _llm_responder(*, messages, response_schema):
        parsed = DocumentExtractionLLMOutput(
            facts=[
                ExtractedFactItem(
                    field_key="purchase_date",
                    raw_value="14-03-2026",
                    normalised_value="2026-03-14",
                    page=1,
                    quote="14-03-2026",
                    confidence=0.96,
                ),
                ExtractedFactItem(
                    field_key="invoice_amount",
                    raw_value="Rs. 134990",
                    normalised_value=134990,
                    page=1,
                    quote="Rs. 134990",
                    confidence=0.98,
                ),
            ],
            events=[
                ExtractedEventItem(
                    event_type="purchase",
                    event_date="2026-03-14",
                    date_precision="date_only",
                    actor="consumer",
                    description="Purchased laptop per invoice.",
                    page=1,
                )
            ],
        )
        return LLMResponse(
            content=parsed.model_dump_json(),
            parsed=parsed,
            model="llama-3.3-70b-versatile",
            provider="groq_mock",
            usage=TokenUsage(100, 40, 140),
            latency_ms=25,
        )

    set_llm_provider(FakeLLMProvider(responder=_llm_responder))

    _, token = await register_and_login(client)
    headers = {"Authorization": f"Bearer {token}"}
    case_resp = await client.post(
        "/api/v1/cases",
        headers=headers,
        json={
            "title": "Invoice extraction test case",
            "category": "electronics",
            "product_or_service": "Laptop",
            "issue_summary": "Laptop failed within warranty period and claim was rejected.",
            "requested_outcome": "repair_or_replacement",
        },
    )
    case_id = case_resp.json()["id"]

    # Reject unsupported MIME type
    bad_type = await client.post(
        f"/api/v1/cases/{case_id}/documents/upload-intents",
        headers=headers,
        json={"filename": "malware.exe", "content_type": "application/x-msdownload", "size_bytes": 100},
    )
    assert bad_type.status_code == 415

    # Reject oversized upload (> 25 MB)
    too_big = await client.post(
        f"/api/v1/cases/{case_id}/documents/upload-intents",
        headers=headers,
        json={"filename": "huge.pdf", "content_type": "application/pdf", "size_bytes": 30 * 1024 * 1024},
    )
    assert too_big.status_code == 413

    # Upload valid PDF via signed URL intent -> PUT -> complete
    pdf_bytes = _make_pdf_bytes(
        "TAX INVOICE\nDate: 14-03-2026\nProduct: Dell XPS 15 Laptop\nAmount: Rs. 134990"
    )
    intent_resp = await client.post(
        f"/api/v1/cases/{case_id}/documents/upload-intents",
        headers=headers,
        json={
            "filename": "../../invoice.pdf",  # path traversal attempt sanitized
            "content_type": "application/pdf",
            "size_bytes": len(pdf_bytes),
        },
    )
    assert intent_resp.status_code == 200
    intent = intent_resp.json()
    doc_id = intent["document_id"]

    put_resp = await client.put(
        intent["upload_url"].replace("http://localhost:8000", ""),
        content=pdf_bytes,
        headers=intent["required_headers"],
    )
    assert put_resp.status_code == 200

    complete_resp = await client.post(
        f"/api/v1/cases/{case_id}/documents/{doc_id}/complete",
        headers=headers,
    )
    assert complete_resp.status_code == 200
    doc_data = complete_resp.json()
    assert doc_data["original_filename"] == "invoice.pdf"
    assert doc_data["status"] == "accepted"

    # Idempotent complete call succeeds without duplicate version
    complete_again = await client.post(
        f"/api/v1/cases/{case_id}/documents/{doc_id}/complete",
        headers=headers,
    )
    assert complete_again.status_code == 200

    # Duplicate SHA-256 detection on second identical upload
    intent2 = (
        await client.post(
            f"/api/v1/cases/{case_id}/documents/upload-intents",
            headers=headers,
            json={
                "filename": "invoice_copy.pdf",
                "content_type": "application/pdf",
                "size_bytes": len(pdf_bytes),
            },
        )
    ).json()
    await client.put(
        intent2["upload_url"].replace("http://localhost:8000", ""),
        content=pdf_bytes,
        headers=intent2["required_headers"],
    )
    complete2 = (
        await client.post(
            f"/api/v1/cases/{case_id}/documents/{intent2['document_id']}/complete",
            headers=headers,
        )
    ).json()
    assert complete2["is_duplicate_of_id"] == doc_id

    # Run extraction pipeline on first document version
    ver = (
        await db_session.execute(
            select(DocumentVersion).where(DocumentVersion.document_id == uuid.UUID(doc_id))
        )
    ).scalar_one()
    await process_document_version(db_session, document_version_id=ver.id)

    doc_after = (
        await client.get(f"/api/v1/cases/{case_id}/documents/{doc_id}", headers=headers)
    ).json()
    assert doc_after["status"] == "ready"
    assert doc_after["extraction_status"] == "succeeded"

    # Verify facts extracted as unreviewed with page-level source location
    facts = (await client.get(f"/api/v1/cases/{case_id}/facts", headers=headers)).json()
    assert len(facts) == 2
    assert all(f["review_status"] == "unreviewed" for f in facts)
    assert facts[0]["source_location"]["page"] == 1

    # Also test DOCX and EML uploads & extraction
    docx_bytes = _make_docx_bytes("Warranty Term: 12 months comprehensive warranty on display and motherboard.")
    d_intent = (
        await client.post(
            f"/api/v1/cases/{case_id}/documents/upload-intents",
            headers=headers,
            json={
                "filename": "warranty.docx",
                "content_type": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                "size_bytes": len(docx_bytes),
            },
        )
    ).json()
    await client.put(
        d_intent["upload_url"].replace("http://localhost:8000", ""),
        content=docx_bytes,
        headers=d_intent["required_headers"],
    )
    await client.post(
        f"/api/v1/cases/{case_id}/documents/{d_intent['document_id']}/complete",
        headers=headers,
    )
    d_ver = (
        await db_session.execute(
            select(DocumentVersion).where(DocumentVersion.document_id == uuid.UUID(d_intent["document_id"]))
        )
    ).scalar_one()
    await process_document_version(db_session, document_version_id=d_ver.id)

    eml_bytes = _make_eml_bytes("Warranty Claim Rejected", "Your warranty claim was rejected due to alleged physical damage.")
    e_intent = (
        await client.post(
            f"/api/v1/cases/{case_id}/documents/upload-intents",
            headers=headers,
            json={
                "filename": "rejection.eml",
                "content_type": "message/rfc822",
                "size_bytes": len(eml_bytes),
            },
        )
    ).json()
    await client.put(
        e_intent["upload_url"].replace("http://localhost:8000", ""),
        content=eml_bytes,
        headers=e_intent["required_headers"],
    )
    await client.post(
        f"/api/v1/cases/{case_id}/documents/{e_intent['document_id']}/complete",
        headers=headers,
    )
    e_ver = (
        await db_session.execute(
            select(DocumentVersion).where(DocumentVersion.document_id == uuid.UUID(e_intent["document_id"]))
        )
    ).scalar_one()
    await process_document_version(db_session, document_version_id=e_ver.id)

    # Spoofed executable disguised as PDF must be rejected on complete
    exe_intent = (
        await client.post(
            f"/api/v1/cases/{case_id}/documents/upload-intents",
            headers=headers,
            json={
                "filename": "fake.pdf",
                "content_type": "application/pdf",
                "size_bytes": 16,
            },
        )
    ).json()
    await client.put(
        exe_intent["upload_url"].replace("http://localhost:8000", ""),
        content=b"MZ\x90\x00\x03\x00\x00\x00fakeexe",
        headers=exe_intent["required_headers"],
    )
    spoof_resp = await client.post(
        f"/api/v1/cases/{case_id}/documents/{exe_intent['document_id']}/complete",
        headers=headers,
    )
    assert spoof_resp.status_code == 415
    assert spoof_resp.json()["error"]["code"] == "DISALLOWED_EXECUTABLE"

    # Corrupt PDF fails visibly and safely during extraction
    corrupt_bytes = b"%PDF-1.7\nthis-is-corrupted-body"
    c_intent = (
        await client.post(
            f"/api/v1/cases/{case_id}/documents/upload-intents",
            headers=headers,
            json={
                "filename": "corrupt.pdf",
                "content_type": "application/pdf",
                "size_bytes": len(corrupt_bytes),
            },
        )
    ).json()
    await client.put(
        c_intent["upload_url"].replace("http://localhost:8000", ""),
        content=corrupt_bytes,
        headers=c_intent["required_headers"],
    )
    await client.post(
        f"/api/v1/cases/{case_id}/documents/{c_intent['document_id']}/complete",
        headers=headers,
    )
    c_ver = (
        await db_session.execute(
            select(DocumentVersion).where(DocumentVersion.document_id == uuid.UUID(c_intent["document_id"]))
        )
    ).scalar_one()
    await process_document_version(db_session, document_version_id=c_ver.id)
    c_doc = (
        await client.get(f"/api/v1/cases/{case_id}/documents/{c_intent['document_id']}", headers=headers)
    ).json()
    assert c_doc["status"] == "failed"
    assert c_doc["error_code"] == "CORRUPT_PDF"
