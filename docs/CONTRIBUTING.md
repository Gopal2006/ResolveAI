# Contributing to ResolveAI

## 1. Engineering principles

- Prefer clear, testable modules over clever abstractions.
- Keep business rules independent of LLM providers and UI frameworks.
- Make privacy and authorisation explicit in every feature.
- Treat external documents and model output as untrusted input.
- Preserve provenance for extracted facts, retrieval, and generated content.
- Avoid speculative features that do not support the primary consumer workflow.

## 2. Before making a change

For a feature or significant fix, describe:

- the user problem;
- intended behaviour and acceptance criteria;
- affected data and API contracts;
- privacy/security implications;
- effect on prompts, retrieval, sources, or model providers;
- migration and rollback needs.

For legal-source changes, include the official source URL, publication date, effective date, reviewer, and affected tests.

## 3. Code quality

- Use type hints and validate data at system boundaries.
- Keep errors explicit and user-safe.
- Make background jobs idempotent and retryable.
- Add unit tests for domain logic and integration tests for database/storage boundaries.
- Add authorisation tests for every new case-scoped endpoint.
- Avoid logging personal data, document contents, prompts containing user evidence, or signed URLs.
- Keep provider-specific SDK code inside adapter modules.
- Pin and review dependency updates.

## 4. AI/RAG changes

Any change to extraction, embeddings, chunking, retrieval, prompts, models, or citation validation must:

1. record the relevant version/configuration;
2. add or update fixed evaluation examples;
3. test unsupported and conflicting evidence;
4. test stale and future-effective legal sources;
5. test prompt injection in uploaded/retrieved content;
6. confirm that no cross-case information can be returned;
7. compare against the evaluation baseline.

Do not merge a change solely because a few manual examples look good.

## 5. Documentation

Update the relevant documentation when behaviour changes:

- product scope: `PRODUCT.md`;
- requirements: `REQUIREMENTS.md`;
- module or deployment design: `ARCHITECTURE.md`;
- ingestion/retrieval/generation: `RAG_PIPELINE.md`;
- persisted entities: `DATA_MODEL.md`;
- request/response contracts: `API.md`;
- handling of personal data or AI risks: `SECURITY_PRIVACY.md`;
- legal corpus or procedures: `DOMAIN_SOURCES.md`;
- quality gates: `EVALUATION.md`;
- delivery sequencing: `ROADMAP.md`.

## 6. Pull request checklist

- [ ] The change solves a stated user problem.
- [ ] Acceptance criteria and tests are included.
- [ ] Authorisation and tenant isolation are verified.
- [ ] Sensitive data is not added to logs or analytics.
- [ ] Error and retry behaviour is defined.
- [ ] Database migrations are safe and reversible where possible.
- [ ] AI/RAG evaluation is updated where relevant.
- [ ] Legal claims rely on approved, effective-date-aware sources.
- [ ] Documentation is updated.
- [ ] No secrets, personal documents, or unapproved datasets are committed.
