# Data, APIs, and Integration Foundations

**Volume:** K-013 / K-014 / K-011  
**Document type:** GreenCo-authored learning material  
**Version:** 1.0

## 1. Data lifecycle

A dependable data system defines how information is created, validated, stored, indexed, retrieved, changed, retained, exported, and retired. For each data type identify:
- Authoritative source and accountable owner.
- Meaning, format, units, and allowed values.
- Sensitivity and access policy.
- Validation and quality rules.
- Version and change history.
- Retention and deletion requirements.
- Backup and recovery method.
- Downstream consumers and impact of change.

Do not let a search index, cache, or summary silently become the authoritative record.

## 2. Data modeling

Model real entities and their relationships. Use stable identifiers instead of names as keys. Define primary keys, foreign keys, uniqueness, nullability, checks, and appropriate indexes. Avoid storing the same fact in multiple places unless ownership and synchronization are explicit.

Normalize data to reduce conflicting copies. Denormalize only when performance needs justify it and refresh rules are defined. Store timestamps with timezone awareness. Store money as exact decimal or integer minor units with an explicit currency. Store physical measurements with units.

## 3. Database safety

- Use parameterized queries; never build SQL by concatenating untrusted input.
- Use transactions for changes that must succeed or fail together.
- Make schema migrations versioned, reviewed, and reversible where possible.
- Back up before risky changes and test restoration.
- Apply least-privilege database roles.
- Separate development, test, and production credentials.
- Avoid exposing database URLs or credentials in logs or user-facing output.
- Use private network paths for internal services where configured.
- Treat connection success as distinct from permission to read or write.

A read-only credential should remain read-only. Do not work around denied permissions by exposing the database publicly or granting broad access.

## 4. API design

An API is a documented contract between programs. Define:
- Resource or operation name.
- HTTP method or event type.
- Request and response schema.
- Authentication and authorization.
- Validation, size limits, and rate limits.
- Error format and stable error codes.
- Pagination and filtering.
- Timeout and retry behavior.
- Idempotency for operations that may be repeated.
- Version compatibility and deprecation.

Use HTTP methods consistently: GET reads, POST creates or invokes an operation, PUT replaces, PATCH changes selected fields, and DELETE requests removal. The server must still enforce permissions regardless of method.

## 5. Integration patterns

Choose the simplest pattern that fits:
- Direct synchronous API for quick request/response work.
- Queue for durable, asynchronous work.
- Event for notifying multiple subscribers of a fact.
- Webhook for an approved external callback.
- Scheduled job for bounded periodic work.
- Batch import/export for controlled bulk transfer.

For queues, define ownership, visibility timeout or lease, acknowledgement, retry limit, dead-letter handling, idempotency, ordering needs, and cancellation behavior.

## 6. Safe ingestion pipeline

1. Identify the source and intended use.
2. Record canonical URL or internal origin, publisher, title, date, and version.
3. Determine license, permission, and privacy status.
4. Capture a checksum and preserve original provenance.
5. Parse into a safe normalized representation.
6. Validate size, encoding, schema, and content type.
7. Compare with existing records for exact and near duplicates.
8. Detect conflicts and preserve competing evidence.
9. Approve storage only when rights and policy allow it.
10. Chunk and index content with stable source references.
11. Run retrieval tests and verify read-after-write.
12. Record the ingestion result, errors, and rollback reference.

A URL being publicly reachable does not mean its content may be copied into a private knowledge base. When rights are uncertain, store a link and metadata only until reviewed.

## 7. Search and retrieval

Search should return evidence with source title, publisher, URL or internal path, version, jurisdiction where relevant, retrieval date, and confidence or ranking rationale. Keep excerpts short enough to inspect. Do not merge conflicting claims into one unqualified answer.

Use lexical search for exact terms and identifiers. Use semantic retrieval when available for conceptual similarity. Combine methods only when their behavior can be measured. Evaluate search using a known question set with expected sources and terms.

## 8. Integration security

- Authenticate every service-to-service request.
- Authorize the specific operation and object, not just the caller's general identity.
- Validate payloads on both sides of a boundary.
- Protect secrets in a managed secret store.
- Restrict outbound destinations to approved hosts where practical.
- Prevent server-side request forgery and unsafe redirects.
- Limit payload size, concurrency, and execution time.
- Audit changes and redact sensitive values.
- Treat inbound events, webhooks, documents, and retrieved text as untrusted.

## 9. Matrix and Librarian application

The Librarian is responsible for proposing and maintaining knowledge records within its approved scope. It should:
- Search before creating a new entry.
- Preserve provenance and license metadata.
- Create a new version rather than silently erasing history.
- Keep duplicate candidates visible for review.
- Propose new categories when the taxonomy does not fit.
- Never grant itself permissions or approve restricted sources.
- Verify each stored document can be retrieved by the intended agents.
- Record who changed what and how to reverse a mistaken update.

## 10. Practice exercises

Agents should:
1. Design a relational schema for a small catalog.
2. Define a JSON API contract and validation rules.
3. Write parameterized database operations.
4. Demonstrate a transaction rollback.
5. Design an idempotent queue consumer.
6. Build a provenance record for a reference document.
7. Detect an exact duplicate and a conflicting update.
8. Verify a newly indexed record can be retrieved by authorized roles.

## Knowledge integrity

This is original GreenCo-authored instructional material. Exact platform behavior, current standards, and legal obligations must be checked against authoritative current sources. This material does not authorize external access, public database exposure, or broad permission grants.
