# India Consumer-Domain Sources

## 1. Purpose and legal-information boundary

This registry defines the initial public source collection for ResolveAI's India-first MVP. It is a starting point for source curation, not a complete legal database or legal opinion.

**Snapshot date: 27 November 2026.** Source status and procedures can change. Before production use, verify each source directly from the issuing authority and obtain qualified legal review. Do not treat search snippets, third-party summaries, or this document as the current text of law.

## 2. Source hierarchy

For legal and procedural information, prefer sources in this order:

1. current official Gazette notification and primary legislation;
2. official consolidated text from India Code or the issuing department;
3. official rules, regulations, circulars, orders, and directions;
4. official government portal guidance and FAQs;
5. reviewed secondary sources only as explanatory context, clearly labelled as secondary.

A government FAQ can be useful for plain-language explanation, but it should not override a statute, rule, or later notification.

## 3. Initial source registry

| Source | Issuer / host | Use | Notes |
|---|---|---|---|
| [Consumer Protection Act, 2019 — India Code](https://www.indiacode.nic.in/indiacode/handle/123456789/15256?view_type=browse) | India Code / Government of India | Primary central consumer-protection legislation | Index sections and amendments; preserve effective dates. |
| [Department of Consumer Affairs — Consumer Protection Acts and Rules](https://consumeraffairs.gov.in/pages/consumer-protection-acts) | Department of Consumer Affairs | Official consolidated list of Acts, rules, amendments, and notifications | Use this page to discover updates, then ingest the actual notification/document. |
| [Consumer Protection (E-Commerce) Rules, 2020](https://consumeraffairs.gov.in/public/upload/files/E%20commerce%20rules_1732703966.pdf) | Department of Consumer Affairs / Gazette notification | Online marketplace and e-commerce issues | Also index subsequent amendments and effective dates. |
| [Consumer Protection (E-Commerce) (Amendment) Rules, 2021](https://consumeraffairs.gov.in/public/upload/files/Consumer%20Protection%20%28E-Commerce%29%20%28Amendment%29%20Rules%2C%202021_1732704241.pdf) | Department of Consumer Affairs / Gazette notification | Amendment history | Do not index as a replacement for the principal rules; represent amendment relationships. |
| [Consumer Protection (E-Commerce) (Amendment) Rules, 2026](https://consumeraffairs.gov.in/public/upload/files/E%20Commerce%20Amendment%20Rules%202026_1789128659.pdf) | Department of Consumer Affairs / Gazette notification | Upcoming amendments affecting e-commerce entities | Gazette notification dated 9 September 2026 states commencement from **1 January 2027**. As of this document's snapshot date, mark this version `upcoming`; do not apply its amended requirements to earlier events or before commencement. Re-verify the notification and exact scope before implementation. |
| [Central Consumer Protection Authority](https://www.ccpa.doca.gov.in/) | CCPA / Government of India | Official information on CCPA role and consumer-rights matters | The CCPA site distinguishes class-level matters from individual grievance routes. |
| [National Consumer Helpline](https://consumerhelpline.gov.in/public/about) | Department of Consumer Affairs | Pre-litigation grievance information and guidance | Official page describes NCH as an alternate pre-litigation grievance mechanism and says consumers may approach the appropriate Consumer Commission if unsatisfied. Re-check current process and contact details. |
| [National Consumer Helpline contact details](https://consumerhelpline.gov.in/public/index.php/contact) | Department of Consumer Affairs | Current official contact/channel information | The page currently lists 1915 and online, app, SMS, and WhatsApp channels; never hard-code contact details without periodic verification. |
| [CCPA official homepage](https://www.ccpa.doca.gov.in/) | CCPA / Government of India | Official entry point for current complaint guidance | Current page points individual grievances to NCH and Consumer Commission registration to e-Jagriti. Follow official links rather than guessing portal URLs. |

## 4. Important verified notes at snapshot date

### Consumer Protection Act, 2019

The Act is the foundational central statute for consumer protection in India and covers goods and services, subject to statutory definitions and exceptions. Relevant topics for the MVP include consumer definitions, consumer rights, unfair trade practices, product liability, consumer dispute redressal commissions, mediation, and limitation.

Section 69 contains a two-year limitation provision for complaints before the relevant Consumer Commission, with a statutory possibility of condonation for sufficient cause and recorded reasons. This is not a simple automated deadline calculator: identifying the cause-of-action date, applicable proceedings, exceptions, and any subsequent law requires legal analysis. ResolveAI may flag timing as a risk and ask the user to seek qualified advice; it must not make a definitive maintainability determination.

Primary source: [India Code — Consumer Protection Act, 2019](https://www.indiacode.nic.in/indiacode/handle/123456789/15256?view_type=browse).

### National Consumer Helpline (NCH)

The Department of Consumer Affairs describes NCH as a pre-litigation grievance-redressal access point. Its official page currently lists toll-free number 1915 and multiple registration channels. It also states that a consumer who is not satisfied may approach the appropriate Consumer Commission.

ResolveAI should describe NCH as a possible early grievance route, not as a court or a guaranteed resolution mechanism. Re-check operating hours, languages, contact numbers, and process before displaying them in-product.

Sources: [NCH overview](https://consumerhelpline.gov.in/public/about), [NCH contact page](https://consumerhelpline.gov.in/public/index.php/contact).

### e-Jagriti and Consumer Commissions

The current CCPA site directs consumers to e-Jagriti for registering grievances with Consumer Commissions. Use the official CCPA link or current government direction to reach the correct filing portal. Do not rely on an unverified or copied portal URL. Filing eligibility, jurisdiction, documents, fees, and procedure must be verified against current official rules and portal instructions.

Source: [CCPA official site](https://www.ccpa.doca.gov.in/).

### 2026 E-Commerce amendment — future commencement

The Department of Consumer Affairs' official Acts and Rules page lists the Consumer Protection (E-Commerce) (Amendment) Rules, 2026. The Gazette notification is dated 9 September 2026 and specifies commencement on **1 January 2027**. At the 27 November 2026 snapshot, it is published but not yet in force.

The source registry must support `upcoming` status and effective-date-aware retrieval. A system that simply retrieves the newest publication could wrongly apply a future rule to an earlier event. Keep publication date and effective date as separate fields.

Source: [2026 Gazette notification](https://consumeraffairs.gov.in/public/upload/files/E%20Commerce%20Amendment%20Rules%202026_1789128659.pdf).

## 5. Initial domain coverage

Start by curating official sources for:

- Consumer Protection Act, 2019 and its amendments/corrigenda;
- Consumer Protection (Consumer Disputes Redressal Commissions) Rules and jurisdiction rules, including amendments;
- Consumer Protection (E-Commerce) Rules, 2020 and amendments;
- Consumer Protection (Mediation) Rules and related regulations;
- official NCH and CCPA guidance;
- relevant sector-specific regulators or standards only when the case category requires them.

Do not attempt to ingest every Indian law in the MVP. Add a source only when there is a clear product use case, an official source, a reviewer, and an effective-date model.

## 6. Source metadata required for ingestion

Every source and version must record:

- official title;
- issuing authority;
- source type;
- jurisdiction;
- canonical official URL;
- publication/notification date;
- effective-from and effective-to dates, if applicable;
- amendment/supersession relationships;
- download/retrieval timestamp;
- content hash;
- review status and reviewer;
- retrieval/indexing version;
- language;
- section/rule/paragraph locator.

Do not overwrite an old source version when a new amendment arrives. Preserve historical versions so an analysis can be evaluated against the law applicable to the relevant event date.

## 7. Source ingestion and review workflow

1. Discover a candidate change from an official issuer page or Gazette.
2. Retrieve the actual official document.
3. Verify title, issuing authority, publication date, and effective date.
4. Compare it with the previous indexed version.
5. Record whether it amends, replaces, corrects, or supplements an existing source.
6. Have a qualified reviewer confirm interpretation and indexing boundaries before marking it approved.
7. Index the new version with its effective-date metadata.
8. Run regression tests for previously evaluated questions.
9. Publish the source update and record who approved it.

Automated monitoring may identify candidate changes, but it must not silently approve legal material.

## 8. Rules for user-facing explanations

- State the source title and relevant section/rule where known.
- Link to the official version and show the effective date relevant to the case.
- Distinguish statute text from government guidance.
- Do not say that a company has "violated the law" as a definitive conclusion; use language such as "these facts may raise an issue under..." and explain what must be verified.
- Do not calculate jurisdiction, compensation, fees, or filing deadlines until the applicable official rules and case facts have been reviewed and tested.
- Do not fabricate case law. Case-law integration is outside the first MVP unless a reliable, licensed/official corpus and citation-validation process are established.

## 9. Maintenance cadence

- Check high-impact official source pages at least monthly during active development and before every production release.
- Re-check a source immediately when an official amendment or notification is announced.
- Review portal URLs and contact information before each release that displays them.
- Record the date and reviewer for every verification.
- Disable or clearly mark sources whose current status cannot be verified.
