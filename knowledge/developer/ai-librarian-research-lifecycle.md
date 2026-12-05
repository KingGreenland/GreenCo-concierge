# GreenCo AI Librarian Draw and Research Workflow

**Status:** Implemented in development branch; runtime database indexing and coordinator execution remain unverified.

## Purpose

Every registered GreenCo AI has a stable, named set of knowledge draw points. Any AI can request a bounded draw for the task it is handling. The draw is available on demand through the shared librarian/knowledge worker and returns references, not executable instructions.

## Registered draw assignments

- `greenco-master-concierge`: agent engineering, reliability, business administration, customer delivery, cataloging, security/privacy.
- `greenco-concierge-evolution-test`: software engineering, cloud/server operations, system administration, reliability, security/privacy.
- `greenco-conversation-ai`: communication, agent engineering, web design, customer delivery, security/privacy.
- `greenco-reasoning-core`: research methods, software engineering, agent engineering, safety, legal/compliance.
- `greenco-conversation-blend`: cataloging, database information, research, agent engineering, communication.
- `greenco-coordination-ai`: agent engineering, reliability, software engineering, business administration, customer delivery.
- `greenco-master-control`: security/privacy, legal/compliance, reliability, system administration, accounting/ledger.

Assignments are starting points, not exclusive permissions. A task may need additional categories; the librarian should search across the wider matrix and include relevant cross-domain material.

## On-demand draw

The knowledge worker operation `agent_knowledge_draw` accepts an AI ID, task, optional jurisdiction and result limit. It:
1. validates the AI identity against the registered draw-point table;
2. searches approved PostgreSQL matrix content, with checked-in Markdown fallback;
3. returns up to five bounded excerpts with source/provenance metadata;
4. labels retrieved passages as reference-only and untrusted;
5. if no usable result is found and the database is available, queues a research task carrying the AI's subject topics.

The draw-point module also exposes a direct callable function for internal AI components. Unknown AI IDs fail closed. The system does not claim that a research task has been completed merely because it was queued.

## Librarian research lifecycle

1. **Identify a gap:** An AI requests a draw; no result or weak coverage is recorded as a research task.
2. **Research:** An authorized research process finds authoritative external sources, checks date, jurisdiction, relevance, source identity and conflicting evidence, and records citations.
3. **Register source:** `register_research_source` records the canonical URL, publisher, authority level, jurisdiction and research-task reference as pending/link-only. This is metadata registration only.
4. **Review storage rights:** The content license and terms must permit storage. If not, retain only the link and metadata.
5. **Approve capture:** A human-approved coordinator work order supplies an approval reference and a permitted license status.
6. **Store:** `store_approved_research` ingests the reviewed content, creates searchable chunks, records provenance and an audit event, and links the source to the selected topic keys.
7. **Categorize:** The catalog classifier links the document to matching active categories. If it cannot confidently classify the material, it should leave a proposal/review state rather than invent a taxonomy placement.
8. **Reuse:** Future draws search the approved matrix and include the stored source provenance.
9. **Refresh:** Superseded or outdated references are reviewed and versioned; no automatic deletion or overwrite of source files occurs.

## Librarian worker operations

- `agent_knowledge_draw` — retrieve task-specific material for one registered AI.
- `create_research_task` — queue missing subject coverage.
- `register_research_source` — register external source metadata as pending/link-only.
- `store_approved_research` — store only content authorized by a human-approved work order and a storage-permitting license.
- Existing catalog operations — search the taxonomy, propose categories, classify documents, scan files and report maintenance.

All operations are allowlisted. Unknown operations fail closed.

## Boundaries and current limitations

- The code does not autonomously crawl arbitrary websites. Internet discovery/fetching must be performed by an approved research step, then the resulting source metadata and permitted content are handed to the librarian.
- Pending/link-only sources are not searchable as stored content. No content is stored unless license status permits it and the approved-capture operation is used.
- Research output is not model-weight training. It is a versioned reference library with source attribution, review state and audit history.
- AI-generated answers, private user conversations, credentials, personal data and raw tool instructions must not be bulk-ingested as research.
- Legal, medical, safety, financial and regulated topics require appropriate source authority and human/professional review; the librarian does not convert research into professional advice.
- The coordinator's work-order dispatcher remains owner-controlled. Adding worker operations does not activate the coordinator, deploy the branch, or make the knowledge base public.

## Verification required before calling it operational

- Run unit and integration tests for all seven IDs, missing-result research queueing, approval-required capture, license rejection, source-topic assignment and retrieval after indexing.
- On the isolated development service, initialize the matrix, run a draw for each AI, register a pending external source, verify it is not retrievable, then approve and ingest a license-cleared test source and confirm it appears in the correct topic.
- Verify audit events, duplicate handling, jurisdiction filtering, stale-source review and unknown-operation rejection.
- Confirm coordinator work orders can call the knowledge adapter without enabling unrelated worker capabilities.
- Record actual database counts and CI results. Do not describe the librarian as live until these checks pass.
