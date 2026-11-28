# ResolveAI

**An evidence-first AI assistant for understanding and resolving consumer complaints.**

ResolveAI helps a consumer turn scattered purchase records, warranty documents, emails, service reports, chats, and receipts into a structured complaint case. It extracts relevant facts, identifies missing or inconsistent evidence, retrieves applicable consumer-protection material, explains possible options in plain language, and helps the consumer prepare clear communications and next steps.

> **Product boundary:** ResolveAI is an information and case-preparation assistant. It is not a law firm, lawyer, court, consumer commission, regulator, or guarantee of an outcome. It must not present generated analysis as a legal opinion or claim that a user will win a dispute.

## Current product assumptions

- **Initial jurisdiction:** India.
- **Initial language:** English, with Hindi support designed into the architecture. Additional Indian languages can follow after evaluation.
- **Initial category:** consumer purchases and services, beginning with product defects, warranty disputes, repair delays, replacements, refunds, and rejected claims.
- **Primary experience:** a private case workspace where the user uploads evidence and receives a cited, explainable case assessment.
- **Product status:** concept and MVP specification. The documents describe a recommended design; they do not imply that an implementation or legal review already exists.
- **Legal-source snapshot:** 27 November 2026. Laws, rules, procedures, portals, and thresholds must be re-verified before any production release or user-facing legal guidance.

## The problem

A consumer may know that something went wrong but not know how to establish it. Evidence is spread across files and conversations. The user may not know which facts matter, what a warranty actually covers, whether a seller or manufacturer has responded inconsistently, what to ask for, or where to raise the issue.

ResolveAI should reduce that confusion without inventing facts or overstating rights.

## Core workflow

1. **Create a case.** Select the product or service, seller, manufacturer, purchase date, location, and a short description of the problem.
2. **Add evidence.** Upload an invoice, warranty document, email, service report, photographs, chat export, or other relevant record.
3. **Review extracted facts.** ResolveAI shows what it read, where it found each fact, and what needs user confirmation.
4. **Build the timeline.** Events are assembled chronologically with links to their supporting documents.
5. **Analyse the issue.** The system separates established facts, user statements, document-derived facts, legal information, inferences, contradictions, and unknowns.
6. **Explore next steps.** The user receives practical options, missing-evidence requests, and draft communications, each with clear caveats and sources.
7. **Prepare a complaint pack.** The user can export a factual summary, timeline, evidence index, and draft communication for review.

## Documentation map

| File | Purpose |
|---|---|
| [`docs/PRODUCT.md`](docs/PRODUCT.md) | Product vision, users, workflow, outputs, and non-goals |
| [`docs/REQUIREMENTS.md`](docs/REQUIREMENTS.md) | Functional and non-functional requirements with acceptance criteria |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | System boundaries, components, data flow, and recommended stack |
| [`docs/RAG_PIPELINE.md`](docs/RAG_PIPELINE.md) | Document ingestion, retrieval, grounding, citations, and generation |
| [`docs/DATA_MODEL.md`](docs/DATA_MODEL.md) | Core entities, relationships, and data ownership |
| [`docs/API.md`](docs/API.md) | Suggested REST API contracts and examples |
| [`docs/SECURITY_PRIVACY.md`](docs/SECURITY_PRIVACY.md) | Privacy, security, threat model, retention, and safe AI behaviour |
| [`docs/DOMAIN_SOURCES.md`](docs/DOMAIN_SOURCES.md) | Indian consumer-law source registry and update policy |
| [`docs/EVALUATION.md`](docs/EVALUATION.md) | Retrieval, answer-quality, citation, safety, and release evaluation |
| [`docs/ROADMAP.md`](docs/ROADMAP.md) | Phased MVP implementation plan |
| [`docs/CONTRIBUTING.md`](docs/CONTRIBUTING.md) | Engineering and documentation contribution standards |

## Recommended MVP architecture

Start with a **modular monolith**, not microservices. Keep clear modules for identity, case management, document processing, source retrieval, analysis, exports, and audit. Run long-running extraction and indexing work in background jobs. Keep original files in private object storage, structured case data in a relational database, and searchable text/vector representations in a retrieval store.

A practical reference stack is:

- Web client: Next.js + TypeScript.
- API and AI orchestration: Python + FastAPI.
- Primary database: PostgreSQL.
- Vector search: pgvector initially; evaluate a dedicated vector database only when scale requires it.
- File storage: private S3-compatible object storage.
- Background jobs: a Redis-backed queue or equivalent managed job system.
- LLM and embedding providers: behind provider interfaces so models can be changed without rewriting the product.

These are recommendations, not hard requirements. Keep provider credentials server-side and never send private documents to a third-party model without an explicit, documented data-processing decision.

## Non-negotiable product principles

1. **Evidence before conclusions.** Show what is known, what supports it, and what remains uncertain.
2. **Citations are inspectable.** A legal claim must link to the exact source version and relevant passage.
3. **No invented law.** If the system cannot retrieve an authoritative, current source, it must say so.
4. **No silent assumptions.** Ask the user to confirm material extracted facts such as dates, amounts, model numbers, and warranty periods.
5. **User control.** Users decide what to upload, share, export, and delete.
6. **Privacy by design.** Case documents are private by default and are not used for model training by default.
7. **Procedural humility.** Explain possible routes and uncertainty; do not guarantee that a complaint is maintainable or successful.
8. **Human review for consequential use.** Drafts and complaint packs are editable and must be reviewed by the user before submission.

## MVP success definition

A first-time user with a straightforward warranty dispute should be able to create a case, upload supporting records, correct extracted facts, see a sourced timeline, understand the plausible issues and unknowns, and produce a usable draft complaint or company escalation email—without the system inventing evidence or legal rules.

See [`docs/ROADMAP.md`](docs/ROADMAP.md) for the proposed delivery sequence and [`docs/EVALUATION.md`](docs/EVALUATION.md) for release gates.
