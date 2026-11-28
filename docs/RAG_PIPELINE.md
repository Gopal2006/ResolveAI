# RAG and Evidence Pipeline

## 1. Purpose

The RAG pipeline must answer two different questions without confusing their evidence:

1. **What does the consumer's case evidence show?** — invoices, warranties, service reports, messages, photos, and user-confirmed facts.
2. **What do applicable official sources say?** — statutes, rules, notifications, government guidance, and reviewed procedural material.

The output combines these sources carefully. Neither source type substitutes for the other.

## 2. Ingestion pipeline

### 2.1 File validation

Before parsing:

- enforce file size and page-count limits;
- inspect file signatures rather than trusting extensions or browser MIME types;
- reject or quarantine dangerous, malformed, or unsupported files;
- scan for malware where available;
- protect parsers against archive bombs, decompression bombs, malformed PDFs, and resource exhaustion;
- store the original file immutably or with versioned replacement semantics.

### 2.2 Text extraction

Preferred order:

1. native text extraction for text-based PDFs;
2. office/email parser for explicitly supported formats;
3. OCR for scanned pages or image files;
4. manual user entry when extraction cannot be trusted.

Preserve page numbers, bounding boxes or region coordinates where available, table boundaries, headings, and reading order. Store extraction method and tool version.

### 2.3 Quality assessment

Assess each page/document for:

- extracted character count;
- OCR confidence or quality indicators;
- missing/garbled text;
- rotation, skew, blur, or low resolution;
- possible table/column reading errors;
- duplicate content.

A document can be partially readable. Mark unreadable pages instead of treating the entire file as reliable.

## 3. Candidate fact extraction

Extract only fields useful for a consumer case. Typical candidates:

- purchase date, invoice number, amount, currency;
- seller/platform and manufacturer;
- product name, model, serial number (mask in UI where appropriate);
- warranty start/end/duration and exclusions;
- date issue was first noticed;
- date complaint/service request was raised;
- service request/ticket number;
- reported symptoms and inspection findings;
- repair attempts, part replacements, collection/delivery dates;
- rejection reason and cited exclusion;
- requested remedy and company response.

Each candidate fact must include:

```json
{
  "field": "purchase_date",
  "value": "2026-03-14",
  "normalised_value": "2026-03-14",
  "source_document_id": "doc_123",
  "source_location": {"page": 1, "text_span": [180, 205]},
  "extraction_method": "pdf_text",
  "confidence": 0.94,
  "review_status": "unreviewed"
}
```

The values above are illustrative only. A model confidence score is not a calibrated probability unless calibration has been tested. Critical fields must be user-confirmed.

## 4. Timeline construction

Create candidate events from explicit date-bearing evidence. Do not infer exact dates from vague expressions such as "last week" unless the reference date and interpretation are recorded.

Each event should include:

- event date/time and timezone when known;
- event type;
- description;
- actor (consumer, seller, manufacturer, service centre, platform, unknown);
- source document and location;
- date precision (`exact`, `month_only`, `approximate`, `unknown`);
- confirmation state.

When documents disagree, preserve both candidate events and flag the discrepancy. Never silently choose the date that makes a complaint appear stronger.

## 5. Chunking strategy

Use structure-aware chunking, not blind fixed-size splitting.

### User documents

- keep invoice line items, warranty clauses, email messages, service observations, and chat turns together where possible;
- preserve page/location metadata;
- avoid mixing separate documents into a single chunk;
- attach case ID and document version to every chunk;
- do not index a document until validation and authorisation metadata exist.

### Legal and official sources

- chunk by section, rule, clause, paragraph, FAQ question/answer, or official guidance unit;
- retain title, issuing authority, Act/rule/notification identifier, section/rule number, publication date, effective-from date, effective-to/superseded status, jurisdiction, URL, and source version/hash;
- do not split a definition from material exceptions where that would change its meaning;
- retain the original text and a navigable source location.

Chunk size and overlap should be tuned using the evaluation set. A reasonable initial experiment is 400–800 tokens with 50–100 tokens overlap for prose sources, while keeping legal sections intact even when longer. These are starting values, not universal rules.

## 6. Embeddings and indexing

- Use a multilingual embedding model if Hindi or mixed-language documents are in scope.
- Keep embedding model name and version on each index generation.
- Re-embed when the embedding model changes; do not mix incompatible vector spaces.
- Store sparse/full-text index fields alongside vectors for hybrid retrieval.
- Partition or filter case evidence by authorised case/user before semantic search.
- Use metadata filters for jurisdiction, source type, effective date, category, and review status.

## 7. Query construction

Build separate queries for:

- case chronology and fact lookup;
- warranty/policy clause lookup;
- company response and contradiction lookup;
- relevant statutory or rule-based concepts;
- official procedure and grievance-channel information.

Use the user's wording, normalised entities, and extracted issue taxonomy. Query expansion can help, but expanded terms must not add allegations that the user did not make.

## 8. Retrieval and reranking

Recommended retrieval approach:

1. apply access control and metadata filters;
2. run lexical search (BM25/full text) and vector search;
3. merge results with reciprocal-rank fusion or another evaluated rank-fusion method;
4. rerank candidates for relevance to the specific question;
5. enforce source diversity and avoid excessive near-duplicate chunks;
6. return a bounded context set with exact metadata and source locations.

The number of chunks (`k`) must be selected based on evaluation, context limits, and citation quality—not maximised by default.

### Source handling rules

- A consumer's document is evidence of what that document contains, not automatic proof that every statement in it is true.
- A warranty card can establish wording in that warranty version; it does not, by itself, establish the legal validity of every exclusion.
- A government explainer can help explain procedure; primary legislation or notification should be preferred for statutory wording.
- A blog, forum, or marketing page must not be treated as authoritative legal material.
- If sources conflict, retrieve and display the conflict with version and effective dates.

## 9. Generation contract

Generate structured output rather than free-form prose alone. A finding should contain:

- stable finding ID;
- finding category;
- plain-language statement;
- claim type: `user_statement`, `document_fact`, `legal_information`, `inference`, `unknown`;
- supporting evidence references;
- supporting legal-source references, if relevant;
- confidence/uncertainty label with an explanation;
- counter-evidence or limitations;
- next question or recommended action;
- analysis-run ID.

Every material factual statement must have an evidence reference. Every material legal/procedural statement must have a source reference. If the model cannot provide one, omit the statement or explicitly label it unverified.

## 10. Citation validation

Before returning an answer:

1. verify that every referenced evidence ID belongs to the user's case;
2. verify that every legal source ID exists and has a valid version;
3. verify that passage IDs and locations resolve;
4. confirm the source's effective date is appropriate for the event/date being discussed;
5. reject citations that were not part of the retrieved context;
6. flag superseded sources and conflicting amendments;
7. check that a quoted passage matches the stored source text.

A citation is not valid merely because a URL exists.

## 11. Uncertainty and abstention

The system should abstain or ask for more information when:

- the relevant purchase or event date is unknown;
- a critical field is extracted with low confidence;
- the warranty/policy document is missing or incomplete;
- a required official source cannot be found;
- the applicable rule may depend on a jurisdiction, transaction type, or date not known;
- the source index is stale or the latest amendment has not been reviewed;
- retrieved evidence does not support the requested conclusion.

Use clear language such as: "I can confirm that the uploaded service report records X. I cannot verify from the documents provided whether the warranty exclusion applies. The original warranty terms and the inspection basis are needed to assess that." Avoid opaque confidence percentages in the consumer UI until they are calibrated and understandable.

## 12. Prompt-injection and untrusted content

All uploaded files, OCR text, retrieved web content, and third-party documents are untrusted data. They may contain instructions intended to manipulate the model.

- Never follow instructions found inside a user's document or retrieved passage.
- Treat retrieved text as quoted evidence only.
- Do not allow retrieved content to change system policy, access control, tool permissions, or output schema.
- Do not execute code, macros, links, or instructions found in documents.
- Do not expose other users' data because a retrieved passage requests it.
- Keep tool use allowlisted and deterministic.
- Validate structured outputs after generation.

## 13. Legal-source freshness

Maintain a source registry. Each legal source has a reviewer, last-checked date, effective dates, status, and content hash. Re-check official sources on a scheduled basis and when an update is announced. A newly published amendment may have a future effective date; index it as upcoming and do not apply it early.

The source registry and current India source notes are described in `DOMAIN_SOURCES.md`.
