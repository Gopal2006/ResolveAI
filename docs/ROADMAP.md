# Product and Engineering Roadmap

This roadmap is ordered around validating the hardest product risk first: can ResolveAI produce a genuinely useful, evidence-linked case assessment without inventing facts or legal rules?

Dates are intentionally not fixed. Move a phase forward only when its exit criteria pass.

## Phase 0 — Validate the problem and boundaries

### Work

- Interview consumers who have experienced warranty, repair, refund, and e-commerce disputes.
- Map the current journey from first issue to company escalation and formal grievance.
- Identify which documents people actually have and which they struggle to obtain.
- Review product language with a consumer-law professional.
- Decide the first narrow issue category and supported file formats.
- Confirm privacy, hosting, and AI-provider constraints.

### Exit criteria

- One clearly defined primary user and first dispute category.
- Five to ten realistic, consented or synthetic example cases.
- Written boundaries for what ResolveAI will and will not say.
- Initial source registry reviewed by a qualified person.

## Phase 1 — Secure case workspace

### Work

- Repository structure, coding standards, CI, environment configuration.
- Authentication and private user workspaces.
- Case CRUD and lifecycle.
- Private object storage and upload intents.
- File validation, size/type limits, and processing-state UI.
- Audit event foundation.

### Exit criteria

- A user can create, update, view, and delete a case.
- A user can upload a supported file securely.
- Cross-user access tests pass.
- Secrets and production data are absent from client bundles and logs.

## Phase 2 — Evidence ingestion and review

### Work

- PDF text extraction.
- Image OCR fallback.
- Page-level source locations.
- Candidate extraction for purchase, product, warranty, complaint, repair, and rejection facts.
- Fact review/correction UI.
- Document status, failure handling, retries, and duplicate detection.

### Exit criteria

- Invoice, warranty, service report, and email examples process end to end.
- Critical extracted facts show their source location and remain unconfirmed until reviewed.
- Poor scans and unreadable documents fail visibly and safely.

## Phase 3 — Timeline and evidence graph

### Work

- Candidate event extraction.
- Timeline view and manual event entry.
- Fact/event-to-document evidence links.
- Contradiction detection for dates, amounts, product IDs, and company explanations.
- User confirmation and correction workflow.

### Exit criteria

- A user can inspect a complete, source-linked chronology.
- Conflicting evidence is visible and not silently resolved.
- Every generated event can be traced to a user statement or document location.

## Phase 4 — Curated legal knowledge and RAG

### Work

- Legal-source registry and version lifecycle.
- Initial curated Consumer Protection Act, rules, amendments, NCH, and CCPA sources.
- Legal source parsing and section-aware chunking.
- Separate case-evidence and official-source retrieval.
- Hybrid retrieval and evaluated reranking.
- Effective-date-aware filtering.
- Citation resolver and validation.

### Exit criteria

- Relevant passages can be retrieved and opened at their source location.
- Upcoming, current, and superseded source versions are handled correctly.
- Retrieval cannot cross case boundaries.
- Fixed retrieval and citation tests meet the initial gates.

## Phase 5 — Evidence-backed analysis and drafting

### Work

- Structured analysis schema.
- Findings classified as fact, user statement, legal information, inference, or unknown.
- Counter-evidence and missing-information questions.
- Safe next-step suggestions.
- Editable escalation email/letter generation.
- Analysis-run provenance and regeneration.

### Exit criteria

- Material factual and legal claims are cited or clearly marked uncertain.
- No fabricated citations in the fixed test set.
- User can edit every draft before export.
- Human reviewers find the result understandable and useful.

## Phase 6 — Private beta and reliability

### Work

- Responsive mobile experience and accessibility improvements.
- User feedback and correction reporting.
- Cost/latency controls, provider fallbacks, quotas, and rate limits.
- Deletion/export verification.
- Monitoring, incident response, backups, and recovery tests.
- Privacy, security, and legal review.

### Exit criteria

- All P0 requirements pass.
- No unresolved critical security, privacy, or legal-source defect.
- A small group of real users can complete the main workflow without developer intervention.
- Quality gates in `EVALUATION.md` pass on the release suite.

## Phase 7 — Controlled expansion

Only after the first category is reliable:

- add more consumer categories and official sector-specific sources;
- introduce Hindi generation and mixed-language document support with dedicated evaluation;
- support additional document formats;
- add advisor-assisted collaboration with explicit permissions;
- add more export formats;
- evaluate additional jurisdictions only with reviewed source corpora.

## Priority order

When time is constrained, prioritise in this order:

1. security and private case ownership;
2. reliable document processing and source locations;
3. user confirmation of facts;
4. useful timeline and contradiction handling;
5. source freshness and exact citations;
6. analysis and drafting quality;
7. visual polish and non-essential automation.

Do not build advanced agent workflows, autonomous filing, or broad multi-agent orchestration before the evidence and citation fundamentals are reliable.
