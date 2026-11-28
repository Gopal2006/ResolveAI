# Initial Architecture and Product Decisions

This file records the decisions currently implied by the specification. Replace or supplement entries with dated ADRs when the implementation begins.

## D-001 — India-first initial jurisdiction

**Status:** Proposed

**Decision:** The first release targets consumer complaints in India.

**Reason:** The core problem and initial official source set are scoped to Indian consumer-protection processes.

**Consequences:** The source registry, date handling, user guidance, and supported procedures must be India-specific. The product must not imply that an India-based source applies to another jurisdiction.

## D-002 — Evidence-first, not chatbot-first

**Status:** Accepted as product direction

**Decision:** The primary unit of work is a consumer case with documents, facts, timeline events, citations, findings, and actions.

**Reason:** Users need to organise evidence and follow a process, not just receive a conversational answer.

**Consequences:** Conversation can be a UI layer later, but it cannot replace structured provenance or review.

## D-003 — Modular monolith for MVP

**Status:** Recommended

**Decision:** Build a modular backend with background workers rather than microservices.

**Reason:** The MVP needs clear module boundaries without distributed-system overhead.

**Consequences:** Keep interfaces clean so components can be split later if scale or team ownership warrants it.

## D-004 — Separate private evidence and official legal sources

**Status:** Accepted

**Decision:** User documents and official legal sources have separate logical indexes and trust labels.

**Reason:** They answer different questions and have different authority, access, and freshness requirements.

**Consequences:** Retrieval must preserve source type and perform authorisation before searching private evidence.

## D-005 — User confirmation for critical extracted facts

**Status:** Accepted

**Decision:** Dates, amounts, product identifiers, warranty terms, and rejection reasons remain provisional until reviewed.

**Reason:** OCR and language models can misread important values; small mistakes can materially affect the analysis.

**Consequences:** The UI needs a fact-review step and the analysis service must use confirmed/unconfirmed state.

## D-006 — No autonomous submission in MVP

**Status:** Accepted

**Decision:** ResolveAI may draft and export communications but will not file complaints or send emails automatically in the first release.

**Reason:** External submission is consequential and requires user review, correct routing, and dependable current procedures.

**Consequences:** All generated outputs remain editable and require explicit user action outside the system.
