"""Curated Indian consumer protection legal corpus seeder.

Snapshot reference: docs/DOMAIN_SOURCES.md (27 November 2026).
These structured statutory and official procedural texts are strictly scoped to
documented official Indian sources and include explicit version/effective-date
metadata (including the upcoming 2026 E-Commerce Amendment effective 2027-01-01).
"""

import asyncio
from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.embeddings.base import EmbeddingProvider
from app.database import close_engine, get_session_factory
from app.knowledge.ingestion import LegalSourceInput, ingest_legal_source

CURATED_INDIA_SOURCES: list[LegalSourceInput] = [
    LegalSourceInput(
        document_identifier="IN-CPA-2019",
        canonical_title="Consumer Protection Act, 2019 (Act No. 35 of 2019)",
        source_type="act",
        issuing_authority="Parliament of India / India Code",
        jurisdiction="India",
        canonical_url="https://www.indiacode.nic.in/indiacode/handle/123456789/15256?view_type=browse",
        version_label="Act 35 of 2019 (India Code consolidated)",
        published_at=date(2019, 8, 9),
        effective_from=date(2020, 7, 20),
        effective_to=None,
        status="current",
        reviewed_by="system_curation_snapshot_2026_11_27",
        review_notes="Verify full text updates on India Code before production launch.",
        raw_text="""
Section 2(7) - Definition of Consumer
"consumer" means any person who buys any goods for a consideration which has been paid or promised or partly paid and partly promised, or under any system of deferred payment, and includes any user of such goods other than the person who buys such goods for consideration paid or promised or partly paid or partly promised, or under any system of deferred payment, when such use is made with the approval of such person, but does not include a person who obtains such goods for resale or for any commercial purpose; or hires or avails of any service for a consideration which has been paid or promised or partly paid and partly promised, or under any system of deferred payment, and includes any beneficiary of such service other than the person who hires or avails of the services for consideration paid or promised, or partly paid and partly promised, or under any system of deferred payment, when such services are availed of with the approval of the first mentioned person, but does not include a person who avails of such service for any commercial purpose. Buying goods or availing services for self-employment for earning livelihood is not excluded as commercial purpose. Includes offline or online transactions through electronic means, teleshopping, direct selling, or multi-level marketing.

Section 2(9) - Consumer Rights
"consumer rights" includes: (i) the right to be protected against the marketing of goods, products or services which are hazardous to life and property; (ii) the right to be informed about the quality, quantity, potency, purity, standard and price of goods, products or services, as the case may be, so as to protect the consumer against unfair trade practices; (iii) the right to be assured, wherever possible, access to a variety of goods, products or services at competitive prices; (iv) the right to be heard and to be assured that consumer's interests will receive due consideration at appropriate fora; (v) the right to seek redressal against unfair trade practice or restrictive trade practices or unscrupulous exploitation of consumers; and (vi) the right to consumer awareness.

Section 2(10) - Defect
"defect" means any fault, imperfection or shortcoming in the quality, quantity, potency, purity or standard which is required to be maintained by or under any law for the time being in force or under any contract, express or implied or as is claimed by the trader in any manner whatsoever in relation to any goods or product and the expression "defective" shall be construed accordingly.

Section 2(11) - Deficiency
"deficiency" means any fault, imperfection, shortcoming or inadequacy in the quality, nature and manner of performance which is required to be maintained by or under any law for the time being in force or has been undertaken to be performed by a person in pursuance of a contract or otherwise in relation to any service, and includes any act of negligence or omission or commission by such person which causes loss or injury to the consumer, and deliberate withholding of relevant information by such person to the consumer.

Section 2(47) - Unfair Trade Practice
"unfair trade practice" means a trade practice which, for the purpose of promoting the sale, use or supply of any goods or for the provision of any service, adopts any unfair method or unfair or deceptive practice, including falsely representing that the goods are of a particular standard, quality, quantity, grade, composition, style or model; making a false or misleading representation concerning the need for, or the usefulness of, any goods or services; giving to the public any warranty or guarantee of the performance, efficacy or length of life of a product or of any goods that is not based on an adequate or proper test thereof; refusing after selling goods or rendering services to take back or withdraw defective goods or to withdraw or discontinue deficient services and to refund the consideration thereof within the period stipulated in the bill or cash memo or receipt or in the absence of such stipulation within thirty days.

Section 34 - Jurisdiction of District Commission
Subject to the other provisions of the Consumer Protection Act, 2019 and notified pecuniary jurisdiction rules, the District Commission has jurisdiction to entertain complaints where the value of the goods or services paid as consideration does not exceed the prescribed threshold. A complaint shall be instituted in a District Commission within the local limits of whose jurisdiction the opposite party resides or carries on business or has a branch office or personally works for gain, or where the cause of action wholly or in part arises, or where the complainant resides or personally works for gain.

Section 35 - Manner in which complaint shall be made
A complaint, in relation to any goods sold or delivered or agreed to be sold or delivered or any service provided or agreed to be provided, may be filed with a District Commission by the consumer to whom such goods are sold or delivered or agreed to be sold or delivered or such service is provided or agreed to be provided, or who alleges unfair trade practice in respect of such goods or service, either electronically or physically in the prescribed manner with applicable fee.

Section 69 - Limitation period
(1) The District Commission, the State Commission or the National Commission shall not admit a complaint unless it is filed within two years from the date on which the cause of action has arisen.
(2) Notwithstanding anything contained in sub-section (1), a complaint may be entertained after the period specified in sub-section (1), if the complainant satisfies the District Commission, the State Commission or the National Commission, as the case may be, that he had sufficient cause for not filing the complaint within such period: Provided that no such complaint shall be entertained unless the District Commission or the State Commission or the National Commission, as the case may be, records its reasons for condoning such delay.

Section 82 to Section 87 - Product Liability
Chapter VI establishes product liability actions where a complainant may claim compensation from a product manufacturer, product service provider, or product seller for any harm caused by a defective product. A product manufacturer is liable if the product contains a manufacturing defect, is defective in design, deviates from manufacturing specifications, does not conform to an express warranty, or fails to contain adequate instructions of correct usage or warnings regarding improper or incorrect usage. A product service provider may be liable if the service was faulty or imperfect or deficient or inadequate in quality, nature or manner of performance, or if there was an act of omission or commission or negligence or conscious withholding of information. A product seller who is not the manufacturer may be liable if the seller exercised substantial control over designing, testing, manufacturing, packaging or labelling, altered or modified the product causing harm, made an express warranty independent of the manufacturer's warranty, or failed to exercise reasonable care in assembling, inspecting or maintaining the product.
""",
    ),
    LegalSourceInput(
        document_identifier="IN-CP-JURISDICTION-RULES-2021",
        canonical_title="Consumer Protection (Jurisdiction of the District Commission, the State Commission and the National Commission) Rules, 2021",
        source_type="rule",
        issuing_authority="Department of Consumer Affairs, Ministry of Consumer Affairs, Food and Public Distribution",
        jurisdiction="India",
        canonical_url="https://consumeraffairs.gov.in/pages/consumer-protection-acts",
        version_label="G.S.R. 912(E) dated 30 December 2021",
        published_at=date(2021, 12, 30),
        effective_from=date(2021, 12, 30),
        effective_to=None,
        status="current",
        reviewed_by="system_curation_snapshot_2026_11_27",
        review_notes="Verify latest pecuniary thresholds on consumeraffairs.gov.in before advising specific commission.",
        raw_text="""
Rule 3 - Jurisdiction of District Commission
The District Consumer Disputes Redressal Commission shall have jurisdiction to entertain complaints where the value of the goods or services paid as consideration does not exceed fifty lakh rupees (Rs. 50 lakh).

Rule 4 - Jurisdiction of State Commission
The State Consumer Disputes Redressal Commission shall have jurisdiction to entertain complaints where the value of the goods or services paid as consideration exceeds fifty lakh rupees (Rs. 50 lakh) but does not exceed two crore rupees (Rs. 2 crore).

Rule 5 - Jurisdiction of National Commission
The National Consumer Disputes Redressal Commission shall have jurisdiction to entertain complaints where the value of the goods or services paid as consideration exceeds two crore rupees (Rs. 2 crore).
""",
    ),
    LegalSourceInput(
        document_identifier="IN-ECOMMERCE-RULES-2020",
        canonical_title="Consumer Protection (E-Commerce) Rules, 2020",
        source_type="rule",
        issuing_authority="Department of Consumer Affairs / Gazette of India",
        jurisdiction="India",
        canonical_url="https://consumeraffairs.gov.in/public/upload/files/E%20commerce%20rules_1732703966.pdf",
        version_label="G.S.R. 462(E) dated 23 July 2020",
        published_at=date(2020, 7, 23),
        effective_from=date(2020, 7, 23),
        effective_to=None,
        status="current",
        reviewed_by="system_curation_snapshot_2026_11_27",
        review_notes="Principal rules; read together with 2021 amendment.",
        raw_text="""
Rule 4 - Duties of e-commerce entities
Every e-commerce entity shall appoint a nodal person of contact or an alternate senior designated functionary who is resident in India to ensure compliance with the provisions of the Act or the rules made thereunder. Every e-commerce entity shall establish an adequate grievance redressal mechanism having regard to the number of grievances ordinarily received by such entity from India, and shall appoint a grievance officer for consumer grievance redressal, and shall display the name, contact details, and designation of such officer on its platform. The grievance officer shall acknowledge the receipt of any consumer complaint within forty-eight hours and redress the complaint within one month from the date of receipt of the complaint. No e-commerce entity shall adopt any unfair trade practice, whether in the course of business on its platform or otherwise. No e-commerce entity shall impose cancellation charges on consumers cancelling after confirming purchase unless similar charges are also borne by the e-commerce entity if they cancel the purchase order unilaterally for any reason.

Rule 5 - Liabilities of marketplace e-commerce entities
A marketplace e-commerce entity shall require sellers through an undertaking to ensure that descriptions, images, and other content pertaining to goods or services on their platform is accurate and corresponds directly with the appearance, nature, quality, purpose and other general features of such good or service. Every marketplace e-commerce entity shall provide clear and accessible information on its platform regarding return, refund, exchange, warranty and guarantee, delivery and shipment, modes of payment, and grievance redressal mechanism, and any other similar information which may be required by users to make informed decisions.

Rule 6 - Duties of sellers on marketplace
No seller offering goods or services through a marketplace e-commerce entity shall adopt any unfair trade practice whether in the course of the offer on the e-commerce entity's platform or otherwise. No such seller shall falsely represent itself as a consumer and post reviews about goods or services or misrepresent the quality or the features of any goods or services. No seller offering goods or services through a marketplace e-commerce entity shall refuse to take back goods, or withdraw or discontinue services purchased or agreed to be purchased, or refuse to refund consideration, if paid, if the goods or services are defective, deficient or spurious, or if the goods or services are not of the characteristics or features as advertised or as agreed to, or if such goods or services are delivered late from the stated delivery schedule: Provided that in the case of late delivery, this sub-rule shall not apply if such late delivery was due to force majeure.
""",
    ),
    LegalSourceInput(
        document_identifier="IN-ECOMMERCE-AMENDMENT-2021",
        canonical_title="Consumer Protection (E-Commerce) (Amendment) Rules, 2021",
        source_type="notification",
        issuing_authority="Department of Consumer Affairs / Gazette of India",
        jurisdiction="India",
        canonical_url="https://consumeraffairs.gov.in/public/upload/files/Consumer%20Protection%20%28E-Commerce%29%20%28Amendment%29%20Rules%2C%202021_1732704241.pdf",
        version_label="Amendment Rules 2021",
        published_at=date(2021, 5, 17),
        effective_from=date(2021, 5, 17),
        effective_to=None,
        status="current",
        reviewed_by="system_curation_snapshot_2026_11_27",
        review_notes="Clarifies nodal officer requirement in Rule 4(1)(b).",
        raw_text="""
Rule 2 - Amendment of Rule 4 of Consumer Protection (E-Commerce) Rules, 2020
Amends Rule 4(1) of the Consumer Protection (E-Commerce) Rules, 2020 regarding appointment of a nodal officer of an e-commerce entity who is resident in India to ensure compliance with the Consumer Protection Act, 2019 and rules made thereunder.
""",
    ),
    LegalSourceInput(
        document_identifier="IN-ECOMMERCE-AMENDMENT-2026",
        canonical_title="Consumer Protection (E-Commerce) (Amendment) Rules, 2026",
        source_type="notification",
        issuing_authority="Department of Consumer Affairs / Gazette of India",
        jurisdiction="India",
        canonical_url="https://consumeraffairs.gov.in/public/upload/files/E%20Commerce%20Amendment%20Rules%202026_1789128659.pdf",
        version_label="Gazette Notification dated 9 September 2026 (Upcoming — commences 1 Jan 2027)",
        published_at=date(2026, 9, 9),
        effective_from=date(2027, 1, 1),
        effective_to=None,
        status="upcoming",
        reviewed_by="system_curation_snapshot_2026_11_27",
        review_notes="Published 2026-09-09 with commencement 2027-01-01. Must remain status='upcoming' until commencement.",
        raw_text="""
Rule 1 - Short title and commencement
These rules may be called the Consumer Protection (E-Commerce) (Amendment) Rules, 2026. They shall come into force on 1 January 2027. Do not apply requirements introduced solely by these 2026 amendment rules to disputes or purchases occurring before 1 January 2027.
""",
    ),
    LegalSourceInput(
        document_identifier="IN-NCH-CCPA-GUIDANCE",
        canonical_title="National Consumer Helpline (NCH) & CCPA Official Grievance Guidance",
        source_type="official_guidance",
        issuing_authority="Department of Consumer Affairs & Central Consumer Protection Authority (CCPA)",
        jurisdiction="India",
        canonical_url="https://consumerhelpline.gov.in/public/about",
        version_label="Official Portal Guidance Snapshot 2026-11-27",
        published_at=date(2026, 11, 27),
        effective_from=date(2020, 7, 20),
        effective_to=None,
        status="current",
        reviewed_by="system_curation_snapshot_2026_11_27",
        review_notes="Re-verify helpline numbers and portal links before production release.",
        raw_text="""
Topic: Pre-litigation Grievance Redressal via National Consumer Helpline (NCH)
The National Consumer Helpline (NCH), operated under the Department of Consumer Affairs, provides an alternate pre-litigation dispute resolution and grievance registration access point for consumers across India. Consumers can register grievances before approaching formal Consumer Commissions via the official helpline (toll-free 1915 as listed on consumerhelpline.gov.in/public/index.php/contact) or official online, mobile app, SMS, and WhatsApp channels. NCH is not a court or adjudicatory tribunal and cannot guarantee resolution; if a consumer remains unsatisfied with the company response or NCH outcome, they may approach the appropriate Consumer Disputes Redressal Commission.

Topic: Formal Filing via e-Jagriti and Consumer Commissions
Official guidance from the Central Consumer Protection Authority (ccpa.doca.gov.in) distinguishes between class-level unfair trade practices / misleading advertisements handled by CCPA and individual consumer grievances. Individual grievances requiring formal adjudication may be registered before the District, State, or National Consumer Disputes Redressal Commission through the official e-Jagriti portal linked from ccpa.doca.gov.in, subject to statutory pecuniary and territorial jurisdiction rules and supporting documentary evidence.
""",
    ),
]


async def seed_india_legal_sources(
    db: AsyncSession, *, embedder: EmbeddingProvider | None = None
) -> int:
    """Seed all curated Indian consumer-protection sources idempotently."""
    count = 0
    for src in CURATED_INDIA_SOURCES:
        await ingest_legal_source(db, src, embedder=embedder)
        count += 1
    return count


async def _cli_main() -> None:
    factory = get_session_factory()
    async with factory() as db:
        total = await seed_india_legal_sources(db)
        print(f"Seeded {total} curated Indian legal sources.")
    await close_engine()


if __name__ == "__main__":
    asyncio.run(_cli_main())
