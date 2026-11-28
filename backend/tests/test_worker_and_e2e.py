"""Deep end-to-end consumer journey & arq worker tests (upload -> extract -> review -> RAG -> draft -> export -> delete)."""

import io
import json
import re
import uuid
from email.message import EmailMessage

import docx
import pymupdf
import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.extraction.fact_extractor import (
    DocumentExtractionLLMOutput,
    ExtractedEventItem,
    ExtractedFactItem,
)
from app.ai.llm import set_llm_provider
from app.ai.llm.base import LLMResponse, TokenUsage
from app.ai.rag.citation_validator import (
    CaseAnalysisLLMOutput,
    MissingInfoQuestion,
    NextStepOption,
    RawFindingOutput,
    RawLegalCitationInput,
)
from app.jobs.dispatcher import enqueue_job
from app.jobs.tasks import (
    run_case_analysis,
    run_case_deletion,
    run_document_deletion,
    run_document_extraction,
    run_export_generation,
)
from app.knowledge.seed_india_law import seed_india_legal_sources
from app.models.analysis import AnalysisRun
from app.models.case import Case
from app.models.document import Document, DocumentChunk
from app.models.draft import Draft, ExportJob
from app.models.event import CaseEvent
from app.models.fact import ExtractedFact
from app.models.job import AuditEvent, ProcessingJob
from app.storage import get_storage_provider
from tests.conftest import FakeArqPool, FakeLLMProvider, register_and_login


def _pdf_invoice() -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text(
        (72, 72),
        "RELIANCE DIGITAL TAX INVOICE\nInvoice No: RD-2026-881\nDate: 14-03-2026\n"
        "Item: Dell XPS 15 9530 Laptop\nTotal Paid: Rs. 1,34,990",
    )
    data = doc.tobytes()
    doc.close()
    return data


def _docx_warranty() -> bytes:
    d = docx.Document()
    d.add_paragraph("DELL INDIA LIMITED WARRANTY")
    d.add_paragraph("Coverage: 12 months comprehensive hardware warranty from purchase date.")
    d.add_paragraph("Exclusion: Physical damage caused by accidental drop or liquid spill is excluded.")
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


def _eml_rejection() -> bytes:
    msg = EmailMessage()
    msg["Subject"] = "Service Request #SR-5521 Warranty Rejection"
    msg["From"] = "service.jaipur@dell-authorized.example"
    msg["To"] = "consumer@example.com"
    msg["Date"] = "Sun, 15 Nov 2026 11:30:00 +0530"
    msg.set_content(
        "Dear Customer, your Dell XPS 15 backlight claim #SR-5521 was rejected on 2026-11-15 "
        "citing physical damage to the LCD panel."
    )
    return msg.as_bytes()


@pytest.mark.asyncio
async def test_processing_job_enqueue_idempotency(
    db_session: AsyncSession, fake_arq: FakeArqPool
) -> None:
    target = uuid.uuid4()
    job1 = await enqueue_job(
        db_session,
        job_type="document_extraction",
        task_name="run_document_extraction",
        target_id=target,
        idempotency_key=f"doc_extract:{target}",
        task_args=(str(target),),
    )
    job2 = await enqueue_job(
        db_session,
        job_type="document_extraction",
        task_name="run_document_extraction",
        target_id=target,
        idempotency_key=f"doc_extract:{target}",
        task_args=(str(target),),
    )
    await db_session.commit()
    assert job1.id == job2.id
    assert len(fake_arq.enqueued) == 1


@pytest.mark.asyncio
async def test_full_end_to_end_laptop_warranty_journey_with_workers(
    client: AsyncClient, db_session: AsyncSession, fake_arq: FakeArqPool
) -> None:
    """Tests the full MVP consumer workflow from registration to cascading deletion."""
    await seed_india_legal_sources(db_session)

    # Smart mock Groq responder handling extraction, grounded analysis, and draft generation
    def _smart_llm(*, messages, response_schema):
        user_msg = messages[1]["content"]
        if response_schema is DocumentExtractionLLMOutput:
            if "RD-2026-881" in user_msg:
                out = DocumentExtractionLLMOutput(
                    facts=[
                        ExtractedFactItem(
                            field_key="purchase_date",
                            raw_value="14-03-2026",
                            normalised_value="2026-03-14",
                            page=1,
                            quote="14-03-2026",
                            confidence=0.97,
                        ),
                        ExtractedFactItem(
                            field_key="invoice_amount",
                            raw_value="Rs. 1,34,990",
                            normalised_value="134999",  # intentional slight error for user correction
                            page=1,
                            quote="Rs. 1,34,990",
                            confidence=0.91,
                        ),
                    ],
                    events=[
                        ExtractedEventItem(
                            event_type="purchase",
                            event_date="2026-03-14",
                            date_precision="date_only",
                            actor="consumer",
                            description="Purchased Dell XPS 15 from Reliance Digital for Rs. 1,34,990.",
                            page=1,
                        )
                    ],
                )
            elif "12 months comprehensive" in user_msg:
                out = DocumentExtractionLLMOutput(
                    facts=[
                        ExtractedFactItem(
                            field_key="warranty_duration",
                            raw_value="12 months comprehensive hardware warranty",
                            normalised_value="12 months",
                            page=1,
                            quote="12 months comprehensive hardware warranty",
                            confidence=0.95,
                        )
                    ],
                    events=[],
                )
            else:
                out = DocumentExtractionLLMOutput(
                    facts=[
                        ExtractedFactItem(
                            field_key="rejection_reason",
                            raw_value="physical damage to the LCD panel",
                            normalised_value="Physical damage",
                            page=1,
                            quote="physical damage to the LCD panel",
                            confidence=0.94,
                        )
                    ],
                    events=[
                        ExtractedEventItem(
                            event_type="rejection",
                            event_date="2026-11-15",
                            date_precision="date_only",
                            actor="service_centre",
                            description="Service centre rejected claim #SR-5521 citing LCD physical damage.",
                            page=1,
                        )
                    ],
                )
            return LLMResponse(
                content=out.model_dump_json(),
                parsed=out,
                model="llama-3.3-70b-versatile",
                provider="groq_mock",
                usage=TokenUsage(150, 75, 225),
                latency_ms=40,
            )

        if response_schema is CaseAnalysisLLMOutput:
            ev_matches = re.findall(r'chunk_id=([0-9a-f-]+)', user_msg)
            law_matches = re.findall(r'legal_chunk_id="([0-9a-f-]+)"', user_msg)
            assert len(ev_matches) >= 1, "Expected retrieved case evidence in analysis prompt"
            assert len(law_matches) >= 1, "Expected retrieved Indian law in analysis prompt"

            out = CaseAnalysisLLMOutput(
                summary=(
                    "Based on uploaded invoice RD-2026-881 and warranty terms, the Dell XPS 15 "
                    "was purchased on 14 March 2026 within the 12-month warranty period. "
                    "The service centre rejected the claim alleging physical damage, which the consumer disputes."
                ),
                findings=[
                    RawFindingOutput(
                        category="warranty",
                        claim_type="document_fact",
                        statement="Invoice confirms purchase on 2026-03-14 for Rs. 1,34,990 within the 12-month warranty window.",
                        evidence_refs=[ev_matches[0]],
                        counterpoints=[],
                    ),
                    RawFindingOutput(
                        category="defect",
                        claim_type="legal_information",
                        statement="Under the Consumer Protection Act, 2019, a manufacturing defect or unfair trade practice may raise consumer rights issues subject to technical verification.",
                        uncertainty="Whether the backlight fault stems from a manufacturing defect or excluded physical damage is disputed.",
                        counterpoints=["Service email cites physical damage exclusion under warranty."],
                        evidence_refs=[ev_matches[-1]],
                        legal_citations=[
                            RawLegalCitationInput(
                                legal_chunk_id=law_matches[0],
                                quoted_span="Consumer Protection",
                            )
                        ],
                    ),
                ],
                missing_information=[
                    MissingInfoQuestion(
                        question="Do you have photographs or an independent technician check showing no external physical damage?",
                        why_it_matters="Helps address the service centre's physical damage exclusion.",
                    )
                ],
                next_steps=[
                    NextStepOption(
                        step="Escalate in writing to Dell Grievance / Nodal Officer and consider NCH (1915) pre-litigation.",
                        rationale="Proportionate escalation before Consumer Commission filing.",
                    )
                ],
                limitations=["Informational assistance only; verify facts and seek legal advice if needed."],
            )
            return LLMResponse(
                content=out.model_dump_json(),
                parsed=out,
                model="llama-3.3-70b-versatile",
                provider="groq_mock",
                usage=TokenUsage(600, 250, 850),
                latency_ms=180,
            )

        # Draft generation response
        return LLMResponse(
            content=(
                "Subject: Escalation of Rejected Warranty Claim #SR-5521 — Dell XPS 15\n\n"
                "Dear Dell Grievance Officer,\n"
                "I purchased a Dell XPS 15 on 2026-03-14 for Rs. 134990. "
                "The display backlight failed and claim #SR-5521 was rejected on 2026-11-15.\n"
                "[NOTE: Review and verify all dates, amounts, and recipient details before sending.]"
            ),
            parsed=None,
            model="llama-3.3-70b-versatile",
            provider="groq_mock",
            usage=TokenUsage(200, 90, 290),
            latency_ms=65,
        )

    set_llm_provider(FakeLLMProvider(responder=_smart_llm))

    # 1. Register & create case
    _, token = await register_and_login(client, email="e2e@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    case_id = (
        await client.post(
            "/api/v1/cases",
            headers=headers,
            json={
                "title": "Dell XPS 15 warranty rejection",
                "category": "electronics",
                "product_or_service": "Laptop",
                "model_or_identifier": "Dell XPS 15 9530",
                "seller_name": "Reliance Digital",
                "manufacturer_name": "Dell",
                "purchase_date": "2026-03-14",
                "location": {"state": "Rajasthan", "city": "Jaipur"},
                "issue_summary": "Display backlight failed within 8 months; service centre wrongly cited physical damage.",
                "requested_outcome": "repair_or_replacement",
            },
        )
    ).json()["id"]

    # 2. Upload 3 evidence files (PDF, DOCX, EML) and execute real arq extraction tasks
    uploads = [
        ("invoice.pdf", "application/pdf", _pdf_invoice()),
        (
            "warranty.docx",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            _docx_warranty(),
        ),
        ("rejection.eml", "message/rfc822", _eml_rejection()),
    ]
    doc_ids: list[str] = []
    storage_keys_before: list[str] = []

    for fname, ctype, content in uploads:
        intent = (
            await client.post(
                f"/api/v1/cases/{case_id}/documents/upload-intents",
                headers=headers,
                json={"filename": fname, "content_type": ctype, "size_bytes": len(content)},
            )
        ).json()
        doc_id = intent["document_id"]
        doc_ids.append(doc_id)
        await client.put(
            intent["upload_url"].replace("http://localhost:8000", ""),
            content=content,
            headers=intent["required_headers"],
        )
        comp = await client.post(
            f"/api/v1/cases/{case_id}/documents/{doc_id}/complete", headers=headers
        )
        assert comp.status_code == 200

        doc_row = (
            await db_session.execute(select(Document).where(Document.id == uuid.UUID(doc_id)))
        ).scalar_one()
        storage_keys_before.append(doc_row.storage_key)

    # Execute the 3 queued extraction jobs via the arq worker task
    extraction_jobs = [j for j in fake_arq.enqueued if j[0] == "run_document_extraction"]
    assert len(extraction_jobs) == 3
    for _task_name, args, _jid in extraction_jobs:
        await run_document_extraction({}, *args)
    db_session.expire_all()

    docs_listed = (await client.get(f"/api/v1/cases/{case_id}/documents", headers=headers)).json()
    assert len(docs_listed) == 3
    assert all(d["status"] == "ready" and d["extraction_status"] == "succeeded" for d in docs_listed)

    # 3. Review extracted facts (confirm purchase_date, correct invoice_amount)
    facts = (await client.get(f"/api/v1/cases/{case_id}/facts", headers=headers)).json()
    assert len(facts) == 4
    assert all(f["review_status"] == "unreviewed" for f in facts)

    purchase_fact = next(f for f in facts if f["field_key"] == "purchase_date")
    amount_fact = next(f for f in facts if f["field_key"] == "invoice_amount")

    await client.patch(
        f"/api/v1/cases/{case_id}/facts/{purchase_fact['id']}",
        headers=headers,
        json={"review_status": "confirmed"},
    )
    corrected = (
        await client.patch(
            f"/api/v1/cases/{case_id}/facts/{amount_fact['id']}",
            headers=headers,
            json={
                "review_status": "corrected",
                "value": 134990,
                "correction_note": "Exact invoice amount is 134990.",
            },
        )
    ).json()
    assert corrected["raw_value"] == "Rs. 1,34,990"
    assert corrected["normalised_value"] == 134990

    # 4. Add manual complaint event & verify chronological timeline
    await client.post(
        f"/api/v1/cases/{case_id}/events",
        headers=headers,
        json={
            "event_type": "complaint",
            "event_at": "2026-11-01",
            "actor": "consumer",
            "description": "Reported backlight failure to Dell support.",
        },
    )
    timeline = (await client.get(f"/api/v1/cases/{case_id}/timeline", headers=headers)).json()
    assert len(timeline) == 3
    assert timeline[0]["event_type"] == "purchase"
    assert timeline[1]["event_type"] == "complaint"
    assert timeline[2]["event_type"] == "rejection"

    # 5. Queue & run case analysis via arq worker task
    start_ana = (
        await client.post(
            f"/api/v1/cases/{case_id}/analyses",
            headers=headers,
            json={"analysis_type": "case_assessment", "language": "en"},
        )
    ).json()
    analysis_id = start_ana["analysis_id"]
    ana_job = [j for j in fake_arq.enqueued if j[0] == "run_case_analysis"][-1]
    await run_case_analysis({}, *ana_job[1])

    ana_result = (
        await client.get(f"/api/v1/cases/{case_id}/analyses/{analysis_id}", headers=headers)
    ).json()
    assert ana_result["status"] == "succeeded"
    assert len(ana_result["findings"]) == 2
    assert ana_result["findings"][0]["claim_type"] == "document_fact"
    assert len(ana_result["findings"][0]["evidence_refs"]) == 1
    assert ana_result["findings"][1]["claim_type"] == "legal_information"
    assert len(ana_result["findings"][1]["citations"]) == 1

    # Resolve citation metadata & passage
    cit_id = ana_result["findings"][1]["citations"][0]["id"]
    cit_detail = (
        await client.get(
            f"/api/v1/cases/{case_id}/analyses/{analysis_id}/citations/{cit_id}",
            headers=headers,
        )
    ).json()
    assert cit_detail["verified"] is True
    assert cit_detail["version_status"] == "current"

    # 6. Create & edit escalation draft
    draft = (
        await client.post(
            f"/api/v1/cases/{case_id}/drafts",
            headers=headers,
            json={"draft_type": "company_escalation_email", "analysis_id": analysis_id},
        )
    ).json()
    edited_draft = (
        await client.patch(
            f"/api/v1/cases/{case_id}/drafts/{draft['id']}",
            headers=headers,
            json={"body": draft["body"] + "\n\nAttached: RD-2026-881."},
        )
    ).json()
    assert edited_draft["version"] == 2

    # 7. Queue & run complaint_preparation_pack export via worker, then download & inspect
    exp = (
        await client.post(
            f"/api/v1/cases/{case_id}/exports",
            headers=headers,
            json={"type": "complaint_preparation_pack"},
        )
    ).json()
    exp_job = [j for j in fake_arq.enqueued if j[0] == "run_export_generation"][-1]
    await run_export_generation({}, *exp_job[1])

    exp_status = (
        await client.get(f"/api/v1/cases/{case_id}/exports/{exp['id']}", headers=headers)
    ).json()
    assert exp_status["status"] == "succeeded"
    dl_path = exp_status["download_url"].replace("http://localhost:8000", "").split("?")[0]
    exported_bytes = (await client.get(dl_path)).content
    pack = json.loads(exported_bytes.decode("utf-8"))
    assert pack["export_type"] == "complaint_preparation_pack"
    assert len(pack["evidence_index"]) == 3
    assert len(pack["facts"]) == 4
    assert len(pack["timeline"]) == 3
    assert len(pack["drafts"]) == 1
    assert "Not legal advice" in pack["disclaimer"]

    # 8. Delete single document via API + worker -> verify storage object & derived chunks removed
    del_doc_id = doc_ids[2]
    del_doc_key = storage_keys_before[2]
    del_doc_resp = await client.delete(
        f"/api/v1/cases/{case_id}/documents/{del_doc_id}", headers=headers
    )
    assert del_doc_resp.status_code == 204
    doc_del_job = [j for j in fake_arq.enqueued if j[0] == "run_document_deletion"][-1]
    await run_document_deletion({}, *doc_del_job[1])

    storage = get_storage_provider()
    assert await storage.head_object(del_doc_key) is None
    remaining_docs = (
        await db_session.execute(select(Document).where(Document.case_id == uuid.UUID(case_id)))
    ).scalars().all()
    assert len(remaining_docs) == 2

    # 9. Delete entire case via API + worker -> verify full cascading purge across storage & DB
    del_case_resp = await client.delete(f"/api/v1/cases/{case_id}", headers=headers)
    assert del_case_resp.status_code == 202
    case_del_job = [j for j in fake_arq.enqueued if j[0] == "run_case_deletion"][-1]
    await run_case_deletion({}, *case_del_job[1])
    db_session.expire_all()

    # All storage files & export artifacts purged
    for key in storage_keys_before:
        assert await storage.head_object(key) is None

    # All derived DB rows purged
    cid = uuid.UUID(case_id)
    assert (await db_session.execute(select(Case).where(Case.id == cid))).scalar_one_or_none() is None
    assert (
        await db_session.execute(
            select(func.count()).select_from(DocumentChunk).where(DocumentChunk.case_id == cid)
        )
    ).scalar_one() == 0
    assert (
        await db_session.execute(
            select(func.count()).select_from(ExtractedFact).where(ExtractedFact.case_id == cid)
        )
    ).scalar_one() == 0
    assert (
        await db_session.execute(
            select(func.count()).select_from(CaseEvent).where(CaseEvent.case_id == cid)
        )
    ).scalar_one() == 0
    assert (
        await db_session.execute(
            select(func.count()).select_from(AnalysisRun).where(AnalysisRun.case_id == cid)
        )
    ).scalar_one() == 0
    assert (
        await db_session.execute(
            select(func.count()).select_from(Draft).where(Draft.case_id == cid)
        )
    ).scalar_one() == 0
    assert (
        await db_session.execute(
            select(func.count()).select_from(ExportJob).where(ExportJob.case_id == cid)
        )
    ).scalar_one() == 0

    # Minimal deletion audit event preserved
    del_audit = (
        await db_session.execute(
            select(AuditEvent).where(
                AuditEvent.case_id == cid, AuditEvent.action == "case.deleted"
            )
        )
    ).scalar_one_or_none()
    assert del_audit is not None

    # All ProcessingJobs completed cleanly
    jobs = (await db_session.execute(select(ProcessingJob))).scalars().all()
    assert all(j.status == "succeeded" for j in jobs)
