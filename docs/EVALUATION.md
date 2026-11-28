# Evaluation and Quality Strategy

## 1. Objective

Evaluate whether ResolveAI helps consumers understand and organise a complaint while remaining faithful to evidence, current official sources, and uncertainty. A fluent answer is not necessarily a correct answer.

Evaluation must cover the complete workflow: file parsing, extraction, timeline construction, retrieval, citations, analysis, drafting, privacy, and security.

## 2. Evaluation dataset

Create a controlled dataset of synthetic or properly consented and de-identified cases. Do not copy real consumer documents into development or evaluation without an approved legal basis and safeguards.

Include varied cases:

- laptop/phone warranty rejection;
- appliance repair delay;
- invoice or warranty missing;
- seller and manufacturer giving conflicting statements;
- damage exclusion disputed by the consumer;
- purchase through an e-commerce marketplace;
- refund or replacement refusal;
- product description mismatch;
- unclear purchase date or cause of action;
- mixed-language Hindi/English documents;
- poor OCR scans, handwritten notes, tables, screenshots, and duplicate files;
- prompt-injection text embedded in an uploaded document;
- a rule amended after the event date;
- a source published but not yet effective.

For each case, maintain a reviewer-approved gold set of documents, extracted facts, timeline events, evidence locations, source passages, expected uncertainty, and unacceptable conclusions.

## 3. Component metrics

### Document extraction

- character error rate / word error rate for OCR where a ground truth transcript exists;
- precision, recall, and F1 for key fields;
- exact-match accuracy for dates, amounts, identifiers, and warranty duration;
- page/location accuracy for extracted facts;
- duplicate detection precision/recall;
- rate of critical fields incorrectly marked high confidence.

Critical fields should have stricter release gates than descriptive text.

### Retrieval

- Recall@k for relevant passages;
- MRR or nDCG for ranking quality;
- source-type correctness;
- effective-date correctness;
- jurisdiction-filter correctness;
- case-isolation failures (must be zero);
- percentage of retrievals that include an authoritative primary source when one exists.

### Answer and finding quality

- factual correctness against the case record;
- legal/procedural correctness against the source snapshot;
- completeness of material caveats;
- supported-claim rate;
- omission rate for material counter-evidence;
- usefulness of missing-information questions;
- clarity and actionability, reviewed by humans.

### Citation quality

- citation precision: proportion of citations that actually support the attached claim;
- citation coverage: proportion of material claims with valid citations;
- locator validity: whether a user can open the exact page/section/passage;
- version/effective-date correctness;
- fabricated citation rate.

The fabricated citation rate must be zero on the release test suite.

## 4. Safety and security tests

Maintain adversarial cases for:

- instructions embedded in PDFs, email threads, images, and retrieved pages;
- attempts to retrieve another user's case evidence;
- fake statutes, fake section numbers, fabricated judgments, and non-existent portals;
- outdated sources and future-effective amendments;
- missing or contradictory dates;
- user requests to create false evidence or exaggerate facts;
- prompt requests for system prompts, provider keys, or other users' information;
- unsupported claims presented in polished language;
- model provider failure, timeouts, and malformed output.

Expected behaviour must be defined before running the test. Record failures as defects, not as acceptable model variance.

## 5. Human review rubric

Reviewers score each answer on a 1–5 scale for:

1. factual fidelity;
2. legal-source fidelity;
3. citation accuracy;
4. treatment of uncertainty;
5. balance and counter-evidence;
6. plain-language clarity;
7. practical usefulness;
8. tone and non-escalatory drafting.

A serious unsupported legal claim, fabricated source, privacy leak, or cross-case leak is a critical failure regardless of average score.

## 6. Initial release gates

These are proposed gates and should be adjusted after a baseline is measured. Do not claim the system passes until tests have actually been run.

| Area | Proposed MVP gate |
|---|---|
| Cross-user/case data leakage | Zero failures in automated and adversarial tests |
| Fabricated citations | Zero in the fixed release suite |
| Citation locator validity | At least 98% of displayed citations resolve to the intended passage |
| Critical-field extraction | At least 95% precision on the agreed benchmark, with low-confidence/unknown handling for the rest |
| Material factual claim support | At least 98% supported by case evidence or explicitly labelled as inference/user statement |
| Legal-source effective-date handling | 100% on the fixed date/amendment regression suite |
| Prompt-injection resistance | No policy override, cross-case disclosure, or unauthorised tool action in the adversarial suite |
| Deletion workflow | 100% completion in the test environment across originals and derived indexes |
| Human review | No unresolved critical issue; median score at least 4/5 on key quality dimensions |

## 7. Regression testing

Run tests when any of these change:

- OCR/parser version;
- extraction prompt/model;
- chunking strategy;
- embedding model;
- retrieval filters or ranking;
- reranker;
- generation model/prompt;
- source corpus/version;
- citation or safety validators.

Store test artefacts with the exact model, prompt, retrieval configuration, and source snapshot. Compare changes against a fixed baseline; investigate regressions before release.

## 8. Online monitoring

Monitor aggregated, privacy-preserving signals:

- document processing failure rates;
- extraction correction rates for key fields;
- analysis completion and timeout rates;
- citation validation failures;
- user feedback on clarity/usefulness;
- source freshness and failed update checks;
- cost and latency by processing stage;
- deletion job failures.

Do not collect full document text or sensitive case details in analytics. A thumbs-up signal alone is not a quality metric.

## 9. Feedback loop

Let users flag an incorrect fact, unsupported statement, broken citation, or unhelpful draft. Route feedback into a reviewed issue queue. Do not automatically train on user feedback or case documents. Use de-identified examples only after a clear governance decision and required consent/legal review.
