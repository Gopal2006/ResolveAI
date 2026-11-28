# Product Specification

## 1. Product summary

ResolveAI is an India-first consumer-complaint assistant. It helps people organise evidence, understand relevant consumer-protection information, identify gaps or contradictions, and prepare the next communication or complaint.

The product is not a general-purpose chatbot with a legal prompt. It is a case-workflow product in which documents, facts, events, source passages, and generated recommendations are linked and reviewable.

## 2. Problem statement

When a product or service fails, consumers often have relevant evidence but lack a reliable way to interpret and organise it. Common difficulties include:

- invoices, warranty cards, emails, support tickets, chats, and service reports are scattered;
- important dates and promises are hard to reconstruct;
- the company may give explanations that conflict with the written warranty or earlier communication;
- people do not know which facts or documents matter;
- legal and procedural information is difficult to interpret;
- consumers struggle to write a clear escalation or complaint.

ResolveAI should make the situation understandable and actionable while preserving the distinction between fact, allegation, inference, and law.

## 3. Product vision

Give every consumer a clear, evidence-backed understanding of their complaint and a practical way to move it forward.

## 4. Target users

### Primary user

An individual consumer in India who has purchased a product or service and is facing an unresolved issue with a seller, manufacturer, platform, or service provider.

### Initial user situations

- a laptop or phone develops a fault during the warranty period;
- a warranty claim is rejected or repeatedly delayed;
- a repair centre reports a different fault from the one the customer reported;
- a seller refuses a refund, replacement, or promised service;
- an online order is defective, missing, misrepresented, or not delivered as promised;
- a consumer has repeated support interactions but no clear resolution.

### Later users

Consumer-support organisations, legal-aid clinics, NGOs, and authorised advisors may be considered after the individual-consumer workflow is reliable. They are not part of the first MVP.

## 5. Jobs to be done

When I have a consumer dispute, I want to:

1. put all relevant evidence in one private place;
2. understand what happened in chronological order;
3. know which statements are supported by documents and which are only my recollection;
4. understand what the warranty, policy, or relevant law says, with source links;
5. identify missing details that could change the assessment;
6. understand realistic next steps and where to raise the issue;
7. prepare a factual, well-organised communication or complaint pack.

## 6. Product principles

- **Evidence-first:** a conclusion must be traceable to evidence or an authoritative source.
- **Plain language:** explain technical and legal concepts without assuming prior knowledge.
- **User-confirmed facts:** extracted dates, amounts, identities, and timelines are provisional until confirmed.
- **Balanced analysis:** include facts that weaken as well as strengthen a possible claim.
- **Current-source awareness:** show the source's issuing authority, effective date, version, and last-checked date.
- **No false certainty:** distinguish an indication from a legal determination.
- **Private by default:** no public case pages or public sharing links by default.

## 7. Core user journey

### Step 1 — Create a case

Collect only what is required to start:

- case title;
- product or service category;
- product/service name and model, where relevant;
- seller, manufacturer, or service provider;
- approximate purchase or service date;
- state and city (only when needed for jurisdiction or local procedure);
- short problem description;
- requested outcome (repair, replacement, refund, service completion, explanation, or other).

Do not require the user to know the applicable law or legal category.

### Step 2 — Upload evidence

Support common formats in the MVP: PDF, JPEG, PNG, and text-based email exports. Consider DOCX and ZIP/chat exports only after safe parsing and malware controls exist.

For each upload, display processing status and let the user remove it. Never silently discard an unreadable file.

### Step 3 — Review extracted information

Show extracted facts with:

- extracted value;
- source document;
- page or location, if available;
- extraction confidence or review flag;
- confirmation state: unreviewed, confirmed, corrected, or rejected.

Critical fields such as purchase date, product model, invoice amount, warranty duration, reported issue date, and rejection reason require confirmation before being used as firm facts.

### Step 4 — Build the case timeline

Display events in chronological order. Each event must show whether it came from a user statement or a document, and link to the supporting evidence. Conflicting dates must remain visible rather than being automatically resolved.

### Step 5 — Generate an evidence-backed assessment

The assessment should be organised into:

1. **What appears to have happened** — concise narrative with evidence links.
2. **Key confirmed facts** — user-confirmed facts and their sources.
3. **Potential issues** — possible warranty, service, product-quality, misleading-representation, or other consumer issues; framed as possibilities.
4. **What supports the consumer's position** — documents and relevant passages.
5. **What may weaken or complicate it** — exclusions, missing records, inconsistent dates, damage evidence, or other relevant facts.
6. **What is still unknown** — precise questions and why they matter.
7. **Possible next steps** — proportionate options, ordered from low-friction escalation to formal routes where appropriate.
8. **Sources** — exact legal and official sources, with effective dates and retrieval dates.

### Step 6 — Prepare an action

The user may generate and edit:

- a short escalation email;
- a formal complaint letter to the seller/manufacturer;
- a concise issue summary for a support portal;
- a factual chronology;
- an evidence index;
- a draft complaint narrative for review.

Generated content must not be submitted automatically in the MVP.

## 8. Core product concepts

| Concept | Meaning |
|---|---|
| Case | A user's consumer dispute workspace |
| Document | An uploaded original file and its processing versions |
| Extracted fact | A candidate fact extracted from a document or entered by the user |
| Event | A dated action or communication in the case timeline |
| Evidence link | The relationship between a fact/event/finding and a source passage or file location |
| Authority source | An official law, rule, notification, government page, or other reviewed source |
| Finding | A generated, evidence-linked observation or possible issue |
| Action | A next step or draft communication |
| Analysis run | A versioned execution of extraction, retrieval, and analysis |

## 9. MVP scope

### Included

- user authentication and private case workspaces;
- create, view, update, and delete a case;
- secure upload and processing of PDF and image files;
- text extraction and OCR fallback;
- user review and correction of extracted facts;
- basic case timeline;
- curated India consumer-law source collection;
- hybrid retrieval over official sources and user documents;
- grounded analysis with citations;
- identification of missing evidence and contradictions;
- editable escalation/complaint drafts;
- export of a case summary and evidence index;
- audit trail for uploads, analysis, edits, and exports.

### Explicitly excluded from the first MVP

- filing a complaint on behalf of a user;
- legal representation or attorney-client services;
- guarantees or predictions of case outcomes;
- automatic contact with a seller, manufacturer, regulator, or court;
- scraping arbitrary websites as the legal knowledge base;
- handling criminal, employment, family, immigration, or other non-consumer disputes;
- automated interpretation of every Indian state-specific law;
- broad multilingual generation before language-specific quality tests exist;
- public case sharing or a social feed.

## 10. Output quality contract

Every material analysis should:

- label user-provided statements separately from document-derived facts;
- attach evidence references to factual statements;
- attach source references to legal/procedural statements;
- state when source coverage is incomplete or potentially outdated;
- list material uncertainty and missing facts;
- avoid asserting that a violation definitively occurred;
- avoid fabricating section numbers, case citations, deadlines, addresses, or filing links;
- include a clear review reminder before the user relies on or sends a generated document.

## 11. Product metrics

### Activation

- percentage of new users who create a case and upload at least one relevant document;
- percentage who review or correct extracted facts;
- time from first upload to first useful, evidence-linked timeline.

### Quality

- fact extraction precision on critical fields;
- percentage of generated factual claims with valid evidence links;
- legal claim citation precision and citation coverage;
- contradiction detection precision/recall;
- missing-information question usefulness;
- user-rated clarity and actionability.

### Safety and trust

- fabricated citation rate (target: zero in release tests);
- unsupported material-claim rate;
- privacy/security incidents;
- percentage of material outputs that correctly disclose uncertainty;
- deletion request completion and verification rate.

Do not optimise for the number of legal claims or the length of generated answers.

## 12. Open product decisions

These decisions should be resolved through user research and testing, not silently assumed:

- whether guest mode is needed or all cases require an account;
- maximum upload size and number of files per case;
- initial model/provider and acceptable data-processing terms;
- whether exports should be PDF, DOCX, or both;
- whether Hindi should launch with English or immediately after the first English beta;
- when to introduce advisor-assisted review.
