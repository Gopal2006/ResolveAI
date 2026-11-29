"""Idempotent evaluator demo data seeder for ResolveAI.

Populates real PostgreSQL records, storage objects, legal citations, and
multi-case workflows so an evaluator can explore the full application via
live backend API Gateway routes without any hardcoded frontend mocks.

Run manually:
    python -m app.seed.demo_data
"""

import asyncio
import hashlib
import logging
from datetime import UTC, date, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.embeddings import get_embedding_provider
from app.ai.embeddings.base import EmbeddingProvider
from app.database import close_engine, get_session_factory
from app.knowledge.seed_india_law import seed_india_legal_sources
from app.models.analysis import AnalysisRun, Finding, LegalCitation
from app.models.case import Case
from app.models.document import Document, DocumentChunk, DocumentPage, DocumentVersion
from app.models.draft import Draft
from app.models.event import CaseEvent
from app.models.fact import ExtractedFact
from app.models.legal_source import LegalSource, LegalSourceChunk, LegalSourceVersion
from app.models.user import Consent, User
from app.security.password import hash_password
from app.storage import get_storage_provider
from app.storage.base import StorageProvider

logger = logging.getLogger(__name__)

EVALUATOR_EMAIL = "evaluator@resolveai.in"
EVALUATOR_PASSWORD = "ResolveAI@2026"
ADMIN_EMAIL = "admin@resolveai.in"
ADMIN_PASSWORD = "ResolveAdmin@2026"
OTHER_USER_EMAIL = "other.consumer@resolveai.in"
OTHER_USER_PASSWORD = "ResolveOther@2026"


async def _get_or_create_user(
    db: AsyncSession,
    *,
    email: str,
    password: str,
    display_name: str,
    role: str = "consumer",
) -> tuple[User, bool]:
    existing = (
        await db.execute(select(User).where(User.email == email))
    ).scalar_one_or_none()
    if existing is not None:
        return existing, False

    user = User(
        email=email,
        display_name=display_name,
        password_hash=hash_password(password),
        role=role,
        status="active",
    )
    db.add(user)
    await db.flush()
    db.add(
        Consent(
            user_id=user.id,
            purpose="case_processing_and_ai_analysis",
            notice_version="2026-11-28-v1",
        )
    )
    return user, True


async def _store_seed_document(
    db: AsyncSession,
    *,
    case: Case,
    user: User,
    storage: StorageProvider,
    filename: str,
    media_type: str,
    text_body: str,
    embedding_provider: EmbeddingProvider,
) -> tuple[Document, DocumentVersion]:
    raw_bytes = text_body.encode("utf-8")
    sha = hashlib.sha256(raw_bytes).hexdigest()
    storage_key = f"cases/{case.id}/seed/{filename}"
    await storage.put_object(storage_key, raw_bytes, media_type)

    doc = Document(
        case_id=case.id,
        uploaded_by_user_id=user.id,
        original_filename=filename,
        declared_media_type=media_type,
        detected_media_type=media_type,
        size_bytes=len(raw_bytes),
        content_sha256=sha,
        storage_key=storage_key,
        status="ready",
    )
    db.add(doc)
    await db.flush()

    version = DocumentVersion(
        document_id=doc.id,
        version_number=1,
        storage_key=storage_key,
        content_sha256=sha,
        extraction_status="succeeded",
        extraction_tool="seed_text_extractor",
        extraction_tool_version="1.0",
        language_detected="en",
        page_count=1,
    )
    db.add(version)
    await db.flush()

    page = DocumentPage(
        document_version_id=version.id,
        page_number=1,
        extracted_text=text_body,
        extraction_method="text",
        quality_metadata={"ocr_applied": False},
    )
    db.add(page)

    vectors = await embedding_provider.embed_texts([text_body])
    chunk = DocumentChunk(
        document_version_id=version.id,
        case_id=case.id,
        chunk_index=0,
        page_number=1,
        locator={"page": 1, "char_start": 0, "char_end": len(text_body)},
        text=text_body,
        token_count=len(text_body.split()),
        embedding=vectors[0],
        embedding_model=embedding_provider.model_name,
    )
    db.add(chunk)
    await db.flush()
    return doc, version


async def seed_evaluator_demo_data(
    db: AsyncSession,
    *,
    storage: StorageProvider | None = None,
    embedding_provider: EmbeddingProvider | None = None,
) -> dict[str, str | int]:
    """Seed Indian legal corpus, evaluator/admin users, and realistic consumer cases."""
    storage_provider = storage or get_storage_provider()
    embedder = embedding_provider or get_embedding_provider()

    seeded_versions = await seed_india_legal_sources(db, embedder=embedder)

    evaluator, eval_created = await _get_or_create_user(
        db,
        email=EVALUATOR_EMAIL,
        password=EVALUATOR_PASSWORD,
        display_name="Priya Sharma",
        role="consumer",
    )
    await _get_or_create_user(
        db,
        email=ADMIN_EMAIL,
        password=ADMIN_PASSWORD,
        display_name="ResolveAI Admin",
        role="admin",
    )
    await _get_or_create_user(
        db,
        email=OTHER_USER_EMAIL,
        password=OTHER_USER_PASSWORD,
        display_name="Rohan Verma",
        role="consumer",
    )

    if not eval_created:
        existing_cases = (
            await db.execute(
                select(Case).where(Case.owner_user_id == evaluator.id, Case.deleted_at.is_(None))
            )
        ).scalars().all()
        if existing_cases:
            await db.commit()
            return {
                "status": "already_seeded",
                "evaluator_email": EVALUATOR_EMAIL,
                "cases_count": len(existing_cases),
                "legal_versions_seeded": seeded_versions,
            }

    # --- Case 1: Active Laptop Warranty Dispute (Full E2E data) ---
    case1 = Case(
        owner_user_id=evaluator.id,
        title="Dell XPS 15 Display Backlight Failure — Warranty Claim Rejected",
        category="electronics",
        product_or_service="Dell XPS 15 (9530) Laptop",
        model_or_identifier="XPS-9530-IN-2026",
        seller_name="Reliance Digital, Jaipur",
        manufacturer_name="Dell India Pvt. Ltd.",
        purchase_date=date(2026, 3, 14),
        location_state="Rajasthan",
        location_city="Jaipur",
        issue_summary=(
            "The laptop display developed a complete backlight failure after 7.5 months of normal "
            "indoor use, well within the 12-month manufacturer warranty. The authorised service "
            "centre rejected the warranty repair citing alleged physical damage without providing "
            "photographic evidence or technical inspection findings."
        ),
        requested_outcome="repair_or_replacement",
        status="active",
    )
    db.add(case1)
    await db.flush()

    _, v_invoice = await _store_seed_document(
        db,
        case=case1,
        user=evaluator,
        storage=storage_provider,
        filename="reliance_digital_tax_invoice.txt",
        media_type="text/plain",
        text_body=(
            "RELIANCE DIGITAL TAX INVOICE\n"
            "Invoice No: RD-JAI-2026-08421\n"
            "Purchase Date: 14 March 2026\n"
            "Buyer: Priya Sharma, Jaipur, Rajasthan\n"
            "Item: Dell XPS 15 (9530) Laptop, Serial: DLXPS9530IN881\n"
            "Total Paid: Rs. 1,34,990 (inclusive of GST)\n"
            "Manufacturer Warranty: 12 Months Standard Onsite Hardware Warranty."
        ),
        embedding_provider=embedder,
    )
    _, v_warranty = await _store_seed_document(
        db,
        case=case1,
        user=evaluator,
        storage=storage_provider,
        filename="dell_warranty_terms.txt",
        media_type="text/plain",
        text_body=(
            "DELL INDIA LIMITED HARDWARE WARRANTY\n"
            "Coverage Period: 12 months from original retail invoice date.\n"
            "Covered Defects: Manufacturing defects in display panel, backlight, motherboard, and battery.\n"
            "Exclusions: Accidental drop damage, liquid spill, or unauthorised third-party tampering."
        ),
        embedding_provider=embedder,
    )
    _, v_rejection = await _store_seed_document(
        db,
        case=case1,
        user=evaluator,
        storage=storage_provider,
        filename="service_centre_rejection_email.eml",
        media_type="message/rfc822",
        text_body=(
            "From: service.jaipur@dell-authorised.example\n"
            "To: evaluator@resolveai.in\n"
            "Date: 15 Nov 2026 11:30:00 +0530\n"
            "Subject: Service Request #SR-2026-5521 Warranty Claim Status\n\n"
            "Dear Priya Sharma,\n"
            "Your warranty repair request #SR-2026-5521 for Dell XPS 15 has been rejected "
            "on 15 November 2026 citing physical damage to the LCD panel. Paid replacement "
            "quote is Rs. 38,500."
        ),
        embedding_provider=embedder,
    )

    facts_case1 = [
        ExtractedFact(
            case_id=case1.id,
            document_version_id=v_invoice.id,
            field_key="purchase_date",
            raw_value="14 March 2026",
            normalised_value="2026-03-14",
            source_location={"page": 1, "span": [55, 84]},
            extraction_method="llm_structured",
            extraction_confidence=0.98,
            review_status="confirmed",
            reviewed_at=datetime.now(UTC),
        ),
        ExtractedFact(
            case_id=case1.id,
            document_version_id=v_invoice.id,
            field_key="invoice_amount",
            raw_value="Rs. 1,34,990",
            normalised_value="134990 INR",
            source_location={"page": 1, "span": [172, 196]},
            extraction_method="llm_structured",
            extraction_confidence=0.99,
            review_status="confirmed",
            reviewed_at=datetime.now(UTC),
        ),
        ExtractedFact(
            case_id=case1.id,
            document_version_id=v_warranty.id,
            field_key="warranty_duration",
            raw_value="12 months from original retail invoice date",
            normalised_value="12 months",
            source_location={"page": 1, "span": [36, 98]},
            extraction_method="llm_structured",
            extraction_confidence=0.96,
            review_status="confirmed",
            reviewed_at=datetime.now(UTC),
        ),
        ExtractedFact(
            case_id=case1.id,
            document_version_id=v_rejection.id,
            field_key="rejection_reason",
            raw_value="citing physical damage to the LCD panel",
            normalised_value="Physical damage alleged by service centre",
            source_location={"page": 1, "span": [190, 260]},
            extraction_method="llm_structured",
            extraction_confidence=0.94,
            review_status="confirmed",
            reviewed_at=datetime.now(UTC),
        ),
        ExtractedFact(
            case_id=case1.id,
            document_version_id=v_rejection.id,
            field_key="paid_repair_quote",
            raw_value="Rs. 38,500",
            normalised_value="38500 INR",
            source_location={"page": 1, "span": [262, 298]},
            extraction_method="llm_structured",
            extraction_confidence=0.91,
            review_status="unreviewed",
        ),
    ]
    db.add_all(facts_case1)

    events_case1 = [
        CaseEvent(
            case_id=case1.id,
            event_type="purchase",
            event_at=datetime(2026, 3, 14, 14, 0, tzinfo=UTC),
            event_date_precision="date_only",
            actor="consumer",
            description="Purchased Dell XPS 15 (9530) from Reliance Digital, Jaipur for Rs. 1,34,990.",
            origin="extracted",
            confirmation_status="confirmed",
            source_document_version_id=v_invoice.id,
        ),
        CaseEvent(
            case_id=case1.id,
            event_type="complaint",
            event_at=datetime(2026, 11, 1, 10, 30, tzinfo=UTC),
            event_date_precision="date_only",
            actor="consumer",
            description="Reported sudden display backlight failure to Dell support; ticket #SR-2026-5521 opened.",
            origin="user_entered",
            confirmation_status="confirmed",
        ),
        CaseEvent(
            case_id=case1.id,
            event_type="repair",
            event_at=datetime(2026, 11, 5, 11, 15, tzinfo=UTC),
            event_date_precision="date_only",
            actor="service_centre",
            description="Submitted laptop at Jaipur authorised service centre for diagnostic check.",
            origin="user_entered",
            confirmation_status="confirmed",
        ),
        CaseEvent(
            case_id=case1.id,
            event_type="rejection",
            event_at=datetime(2026, 11, 15, 11, 30, tzinfo=UTC),
            event_date_precision="exact",
            actor="service_centre",
            description="Service centre rejected warranty claim citing LCD physical damage and quoted Rs. 38,500.",
            origin="extracted",
            confirmation_status="disputed",
            source_document_version_id=v_rejection.id,
        ),
    ]
    db.add_all(events_case1)

    # Link citations to real LegalSourceChunk rows from IN-CPA-2019
    cpa_chunk_stmt = (
        select(LegalSourceChunk, LegalSourceVersion)
        .join(LegalSourceVersion, LegalSourceChunk.source_version_id == LegalSourceVersion.id)
        .join(LegalSource, LegalSourceVersion.legal_source_id == LegalSource.id)
        .where(
            LegalSource.document_identifier == "IN-CPA-2019",
            LegalSourceVersion.status == "current",
        )
        .order_by(LegalSourceChunk.section_number.asc())
    )
    cpa_chunks = (await db.execute(cpa_chunk_stmt)).all()

    analysis1 = AnalysisRun(
        case_id=case1.id,
        requested_by_user_id=evaluator.id,
        status="succeeded",
        analysis_type="case_assessment",
        language="en",
        model_provider="groq",
        model_name_version="llama-3.3-70b-versatile",
        fact_snapshot_hash="seed_snapshot_case1_v1",
        summary=(
            "Your laptop developed a display backlight failure within the 12-month manufacturer "
            "warranty period. Under the Consumer Protection Act, 2019, a component failure during "
            "normal use may constitute a product defect or service deficiency unless the service "
            "centre substantiates an exclusion such as physical damage."
        ),
        missing_information=[
            {
                "question": "Did the service centre share photographs or a written technical job-sheet showing external physical damage?",
                "why_it_matters": "An unsubstantiated physical-damage exclusion can be challenged as an unfair trade practice.",
            }
        ],
        next_steps=[
            {
                "title": "Send formal written escalation to Dell Customer Relations",
                "description": "Request the technical inspection report, photographic proof, and warranty repair within 7 working days.",
            },
            {
                "title": "Register grievance on National Consumer Helpline (1915 / consumerhelpline.gov.in)",
                "description": "Attach your invoice, warranty document, and rejection email if no satisfactory response is received.",
            },
        ],
        limitations=[
            "This assessment is informational only and does not constitute legal advice.",
            "Whether physical damage occurred is a factual technical question requiring inspection records.",
        ],
        started_at=datetime(2026, 11, 16, 9, 0, tzinfo=UTC),
        completed_at=datetime(2026, 11, 16, 9, 0, 12, tzinfo=UTC),
    )
    db.add(analysis1)
    await db.flush()

    f1 = Finding(
        analysis_run_id=analysis1.id,
        category="warranty_coverage",
        claim_type="document_fact",
        statement=(
            "The Dell XPS 15 was purchased on 14 March 2026 for Rs. 1,34,990 with a 12-month "
            "standard hardware warranty, so the 1 November 2026 failure occurred within warranty."
        ),
        evidence_refs=["reliance_digital_tax_invoice.txt (p.1)", "dell_warranty_terms.txt (p.1)"],
        counterpoints=[],
    )
    f2 = Finding(
        analysis_run_id=analysis1.id,
        category="applicable_law",
        claim_type="legal_information",
        statement=(
            "Under Section 2(10) and Section 2(11) of the Consumer Protection Act, 2019, a fault "
            "or shortcoming in goods or inadequacy in warranty service performance may qualify as "
            "a defect or deficiency in service, and complaints may be filed within 2 years under Section 69."
        ),
        evidence_refs=[],
        counterpoints=["Warranty exclusions apply if the opposite party proves accidental physical damage."],
    )
    f3 = Finding(
        analysis_run_id=analysis1.id,
        category="disputed_rejection",
        claim_type="inference",
        statement=(
            "Because the rejection email cites LCD physical damage without attaching inspection "
            "photographs or a technical report, you have grounds to demand written evidence before "
            "accepting any Rs. 38,500 paid-repair charge."
        ),
        uncertainty="Independent physical inspection could confirm or refute external panel stress.",
        evidence_refs=["service_centre_rejection_email.eml (p.1)"],
        counterpoints=["If physical impact marks exist on the screen bezel, warranty exclusion may hold."],
    )
    f4 = Finding(
        analysis_run_id=analysis1.id,
        category="consumer_account",
        claim_type="user_statement",
        statement="You reported that the backlight failed during normal indoor use without any impact.",
        evidence_refs=[],
        counterpoints=[],
    )
    db.add_all([f1, f2, f3, f4])
    await db.flush()

    if cpa_chunks:
        target_chunk, target_ver = cpa_chunks[0]
        db.add(
            LegalCitation(
                finding_id=f2.id,
                legal_source_version_id=target_ver.id,
                chunk_id=target_chunk.id,
                quoted_span=target_chunk.text[:240],
                locator={"section_number": target_chunk.section_number or "Section 2(10)"},
                citation_role="primary_authority",
                verified=True,
                verification_note="Verified against ingested IN-CPA-2019 corpus.",
            )
        )

    drafts_case1 = [
        Draft(
            case_id=case1.id,
            analysis_run_id=analysis1.id,
            draft_type="company_escalation_email",
            tone="clear_and_firm",
            language="en",
            version=1,
            status="draft",
            body=(
                "Subject: Formal Escalation — Warranty Repair Rejection (#SR-2026-5521) | Dell XPS 15\n\n"
                "Dear Dell India Customer Relations Team,\n\n"
                "I am escalating the rejection of my warranty repair request (#SR-2026-5521) for my "
                "Dell XPS 15 (9530), purchased on 14 March 2026 from Reliance Digital, Jaipur "
                "(Invoice No: RD-JAI-2026-08421, Amount: Rs. 1,34,990).\n\n"
                "The laptop display developed a backlight failure on 1 November 2026 during normal "
                "indoor use — well within the 12-month manufacturer warranty. On 15 November 2026, "
                "your Jaipur authorised service centre rejected the claim citing 'physical damage to "
                "the LCD panel' and quoted Rs. 38,500 without providing a signed technical report "
                "or photographic evidence.\n\n"
                "Please provide within 7 working days:\n"
                "1. Written technical inspection findings and high-resolution photographs substantiating the alleged damage.\n"
                "2. Re-inspection and warranty repair/replacement if no external impact damage is established.\n\n"
                "Failing a satisfactory resolution, I will register a formal grievance on the National "
                "Consumer Helpline and pursue remedies under the Consumer Protection Act, 2019.\n\n"
                "Sincerely,\nPriya Sharma\nJaipur, Rajasthan"
            ),
        ),
        Draft(
            case_id=case1.id,
            analysis_run_id=analysis1.id,
            draft_type="formal_complaint_letter",
            tone="formal",
            language="en",
            version=1,
            status="draft",
            body=(
                "To,\nThe Grievance Officer,\nDell India Pvt. Ltd.\n\n"
                "Subject: Formal Notice Regarding Unjustified Rejection of Warranty Claim (#SR-2026-5521)\n\n"
                "1. Complainant: Priya Sharma, Jaipur, Rajasthan.\n"
                "2. Product Details: Dell XPS 15 (9530), Serial DLXPS9530IN881, purchased on 14-03-2026 "
                "for Rs. 1,34,990 under a 12-month manufacturer warranty.\n"
                "3. Cause of Action: Unsubstantiated rejection of backlight defect repair on 15-11-2026.\n"
                "4. Relief Sought: Free-of-cost repair or replacement under warranty within 15 days.\n\n"
                "[VERIFY ALL DETAILS BEFORE DISPATCH]"
            ),
        ),
    ]
    db.add_all(drafts_case1)

    # --- Case 2: Draft E-Commerce Refund Case (Ready for user review & live analysis) ---
    case2 = Case(
        owner_user_id=evaluator.id,
        title="QuickMart Grocery App — Missing Refund for Cancelled Order #QM-88412",
        category="ecommerce",
        product_or_service="Online Grocery Order #QM-88412",
        seller_name="QuickMart Retail Technologies Pvt. Ltd.",
        purchase_date=date(2026, 11, 10),
        location_state="Karnataka",
        location_city="Bengaluru",
        issue_summary=(
            "Prepaid order #QM-88412 of Rs. 2,480 was cancelled by the seller due to item "
            "unavailability on 10 November 2026. Despite an automated confirmation promising a "
            "refund within 5-7 business days, no refund has been credited after 18 days."
        ),
        requested_outcome="refund",
        status="draft",
    )
    db.add(case2)
    await db.flush()

    _, v_qm = await _store_seed_document(
        db,
        case=case2,
        user=evaluator,
        storage=storage_provider,
        filename="quickmart_cancellation_receipt.txt",
        media_type="text/plain",
        text_body=(
            "QUICKMART ORDER CANCELLATION RECEIPT\n"
            "Order ID: #QM-88412\n"
            "Date: 10 November 2026\n"
            "Amount Paid via UPI: Rs. 2,480\n"
            "Status: Cancelled by Merchant (Out of stock)\n"
            "Refund SLA: 5-7 working days to original UPI account."
        ),
        embedding_provider=embedder,
    )
    db.add_all(
        [
            ExtractedFact(
                case_id=case2.id,
                document_version_id=v_qm.id,
                field_key="invoice_amount",
                raw_value="Rs. 2,480",
                normalised_value="2480 INR",
                source_location={"page": 1, "span": [82, 110]},
                extraction_method="llm_structured",
                extraction_confidence=0.97,
                review_status="unreviewed",
            ),
            ExtractedFact(
                case_id=case2.id,
                document_version_id=v_qm.id,
                field_key="cancellation_date",
                raw_value="10 November 2026",
                normalised_value="2026-11-10",
                source_location={"page": 1, "span": [58, 81]},
                extraction_method="llm_structured",
                extraction_confidence=0.96,
                review_status="unreviewed",
            ),
        ]
    )
    db.add(
        CaseEvent(
            case_id=case2.id,
            event_type="purchase",
            event_at=datetime(2026, 11, 10, 9, 15, tzinfo=UTC),
            event_date_precision="exact",
            actor="platform",
            description="Order #QM-88412 (Rs. 2,480) cancelled by QuickMart; refund promised in 5-7 days.",
            origin="extracted",
            confirmation_status="unreviewed",
            source_document_version_id=v_qm.id,
        )
    )

    # --- Case 3: Resolved Smartwatch Replacement Case ---
    case3 = Case(
        owner_user_id=evaluator.id,
        title="AeroFit SmartWatch — Replacement Delayed Beyond 45 Days",
        category="electronics",
        product_or_service="AeroFit Pro GPS Smartwatch",
        seller_name="AeroFit Official Store",
        manufacturer_name="AeroFit Wearables India",
        purchase_date=date(2026, 6, 2),
        location_state="Maharashtra",
        location_city="Mumbai",
        issue_summary=(
            "Smartwatch heart-rate sensor stopped working within 3 months. After escalating via "
            "a formal complaint letter, AeroFit shipped a brand-new replacement unit."
        ),
        requested_outcome="repair_or_replacement",
        status="resolved",
    )
    db.add(case3)

    await db.commit()
    return {
        "status": "seeded",
        "evaluator_email": EVALUATOR_EMAIL,
        "cases_count": 3,
        "legal_versions_seeded": seeded_versions,
    }


async def _main() -> None:
    session_factory = get_session_factory()
    try:
        async with session_factory() as db:
            result = await seed_evaluator_demo_data(db)
            print("Seed result:", result)
    finally:
        await close_engine()


if __name__ == "__main__":
    asyncio.run(_main())
