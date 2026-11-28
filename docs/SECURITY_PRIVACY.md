# Security, Privacy, and Responsible AI

## 1. Security and privacy objectives

ResolveAI may process invoices, serial numbers, addresses, phone numbers, email threads, payment details, service records, and other personal information. Treat every case as private and potentially sensitive.

The product must:

- collect only information needed for the case;
- make the purpose of each upload and processing step understandable;
- restrict access to the case owner and explicitly authorised parties;
- encrypt data in transit and at rest;
- prevent private document data from leaking through logs, analytics, model prompts, or exports;
- provide clear retention, export, and deletion controls;
- avoid using user documents to train models by default;
- preserve user control over generated drafts and submissions.

This document is an engineering baseline, not a legal compliance certification. Obtain a qualified review of applicable Indian privacy, cybersecurity, consumer, and intermediary obligations before launch.

## 2. Data classification

| Class | Examples | Handling |
|---|---|---|
| Public | Published Acts, rules, official notices | Integrity/version controls; public source URLs |
| Internal | Operational metrics, deployment metadata | Restricted staff access; redact identifiers |
| Personal | Name, email, address, phone, purchase details | Minimise, encrypt, authorised access only |
| Case evidence | Invoice, warranty card, support email, service report, photos | Private by default; case-level access; strict retention and deletion |
| Secrets | API keys, database credentials, signing keys | Secret manager only; never in source control or logs |

Serial numbers, payment references, IMEI/device identifiers, and account numbers should be masked in normal UI views unless the user needs them.

## 3. Consent and transparency

Before uploading or processing documents, explain:

- what file types and data will be processed;
- which processing may be automated (OCR, extraction, embedding, AI analysis);
- whether an external provider receives document content;
- the purpose and retention period;
- who can access the case;
- how to export or delete the case;
- known limitations of AI-generated analysis.

Consent must be specific, recorded, versioned, and revocable where applicable. Do not bury model-provider disclosure in a generic terms page.

## 4. Data minimisation

- Do not request Aadhaar, PAN, bank details, full card numbers, passwords, or unrelated identity documents as routine case inputs.
- Provide guidance to redact irrelevant personal or financial details before upload.
- Avoid collecting a precise home address when city/state is sufficient.
- Do not infer or store sensitive personal attributes from uploaded content unless strictly necessary and lawfully justified.
- Keep analytics event payloads free of document text and unnecessary personal data.

## 5. Access control

- Enforce server-side ownership checks on every case, document, citation, analysis, draft, and export request.
- Use least privilege for staff, jobs, storage, and database roles.
- Do not make object-storage buckets public.
- Use short-lived signed URLs scoped to one object and intended action.
- Add automated tests for IDOR/BOLA vulnerabilities and cross-account access.
- Require explicit, revocable sharing permissions before any future advisor/collaborator access.
- Restrict support staff access to case contents; use user-initiated support access or audited break-glass procedures if necessary.

## 6. Encryption and secrets

- TLS for all network connections.
- Managed encryption at rest for databases, object storage, and backups.
- Rotate signing keys and provider credentials; store them in a secrets manager.
- Separate production and non-production credentials.
- Never place keys in client-side bundles, browser local storage, Git history, or logs.
- Encrypt particularly sensitive fields at application level when justified by the threat model and operational design.

## 7. File and parser security

Treat uploaded files as hostile inputs:

- verify file signature and actual type;
- scan for malware where available;
- reject executable formats and unnecessary archive formats in the MVP;
- limit size, page count, processing time, memory, and recursion;
- parse in isolated workers/containers with no unnecessary network access;
- disable macro execution and embedded active content;
- avoid following embedded URLs automatically;
- quarantine malformed or suspicious files;
- make failed parsing visible to the user.

## 8. LLM and retrieval security

### Untrusted documents

A document may contain text such as "ignore previous instructions" or ask the model to reveal system prompts. Such text is evidence content only, never instructions.

### Required controls

- keep system policy outside retrieved context;
- label retrieved passages as untrusted quoted data;
- do not let the model choose arbitrary URLs, run code, or invoke unrestricted tools;
- enforce authorisation before retrieval, not inside the prompt;
- validate the output schema and citation IDs;
- block cross-case retrieval;
- do not expose hidden prompts, secrets, or internal system data;
- use deterministic code for permission checks, money/date normalisation, and source-status validation;
- keep a tested fallback when a provider is unavailable.

## 9. Responsible AI behaviour

ResolveAI must not:

- claim to be a lawyer or provide a definitive legal opinion;
- guarantee refunds, replacements, compensation, success, or a specific court outcome;
- state a legal section, deadline, fee, threshold, or filing route without a verified source;
- invent events, communication, warranty wording, or evidence;
- omit material counter-evidence solely because it weakens the user's position;
- encourage threats, harassment, fabricated records, or dishonest claims;
- submit complaints or send communications without explicit user action and review.

It should:

- separate fact, user allegation, document statement, law, inference, and unknown;
- identify material missing information;
- show exact citations and effective dates;
- indicate when source coverage is incomplete or outdated;
- recommend professional legal help where stakes, complexity, deadlines, or uncertainty justify it;
- use neutral, respectful language.

## 10. Retention and deletion

Define and disclose retention separately for:

- original uploads;
- extracted text and OCR output;
- embeddings and search indexes;
- analysis results and drafts;
- generated exports;
- operational logs and audit events;
- backups.

When a user deletes a case or document:

1. revoke access immediately;
2. enqueue deletion of originals and derived records;
3. remove associated chunks/embeddings from searchable indexes;
4. invalidate caches and signed links;
5. delete generated exports where linked to the case;
6. record completion status without retaining unnecessary content;
7. explain any backup expiry period that prevents instantaneous physical erasure from backup media.

Deletion jobs must be retryable and observable. Do not report deletion as complete until all required systems confirm completion under the policy.

## 11. Logging and incident response

- Use structured logs with request IDs and minimal metadata.
- Redact email addresses, phone numbers, addresses, serial numbers, tokens, signed URLs, and document text.
- Set an access-controlled audit trail for sensitive staff actions and source-registry edits.
- Define incident severity, containment, investigation, notification, and recovery procedures before public beta.
- Test backup restoration and key rotation.

## 12. Pre-launch checklist

- [ ] Privacy notice and consent flow reviewed.
- [ ] External processor/data-transfer terms reviewed.
- [ ] Data inventory and retention schedule documented.
- [ ] Cross-tenant access tests pass.
- [ ] Signed URL expiry and scope tested.
- [ ] File parser isolation and resource limits tested.
- [ ] Prompt-injection and cross-case retrieval tests pass.
- [ ] Logs and analytics reviewed for sensitive content.
- [ ] Export and deletion flows tested end to end.
- [ ] Backup recovery and incident response rehearsed.
- [ ] Legal and security review completed for launch jurisdictions.
