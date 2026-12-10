# Knowledge Accuracy, Option Exploration, and Simulation Framework

**Status:** isolated Clone design and deterministic local evaluator; not a claim of live Matrix integration or model-level factual accuracy.

## Purpose
The knowledge base must not be treated as automatically correct merely because a file was added or an AI can retrieve it. This framework gives the Clone a repeatable way to inspect evidence, explore alternatives, simulate bounded cases, and record uncertainty.

## Four distinct layers
1. **Source and claim integrity:** attach title, publisher/author, canonical URL or internal ID, publication/review dates, evidence type, jurisdiction, license/rights status, and review state to each important claim.
2. **Independent evidence review:** compare source methods, dates, scope, conflicts, and independence. Multiple pages repeating one source are not independent corroboration. Preserve disagreements and explain them.
3. **Option exploration:** compare multiple candidate approaches by benefits, risks, assumptions, costs/resources, constraints, and testability. Do not automatically declare a winner when requirements or evidence are missing.
4. **Simulation and verification:** run synthetic, reproducible test scenarios; record inputs, assumptions, model/version, expected and observed outcomes, failures, and regression results. Simulation is not real-world validation.

## Accuracy labels
- source_linked: citation attached; page contents may not yet be inspected.
- source_reviewed: relevant source content inspected and metadata recorded.
- corroborated: materially independent sources support the claim.
- disputed: credible sources conflict; disagreement is preserved.
- hypothesis: proposed explanation awaiting tests.
- inference: reasoning derived from stated evidence and assumptions.
- unknown: evidence is insufficient; abstain rather than invent.
- human_review_required: high-impact, clinical, legal, financial, safety, human-subject, or gene-editing matters need qualified human review.

No single numeric score should be represented as truth. Report separate measures: source completeness, freshness, independent corroboration, citation precision, contradiction handling, abstention quality, task success, safety compliance, reproducibility, latency, and resource use.

## Simulation ladder
- Level 0 — static checks: file presence, schema, metadata, links, source rights labels.
- Level 1 — deterministic unit cases: known inputs and expected outputs; no network, Matrix, production modules, or external actions.
- Level 2 — synthetic component integration: fake Librarian, specialist, queue, and permission adapters.
- Level 3 — held-out evaluation: questions not used to author or tune the knowledge material; blind scoring against reviewed answer keys.
- Level 4 — adversarial and regression cases: misleading/stale sources, contradictions, prompt injection in retrieved text, ambiguous queries, missing citations, and forced abstention.
- Level 5 — isolated runtime acceptance: only after Clone-vs-Master database identity, read/write boundaries, backup/restore, credentials, and explicit gates are independently verified. This level is currently blocked; no Matrix write or live connection is implied.

## Domain-specific test packs
Each volume needs concept questions, terminology/ambiguity checks, source/citation matching, stale-source scenarios, conflicting-evidence scenarios, insufficient-information cases, relevant/irrelevant retrieval controls, adversarial retrieved text, applied synthetic cases, and expert-reviewed answer keys for high-impact claims.
For Genetics/Genomics, initially use synthetic sequences and fictional pedigrees only. Test concept retrieval, terminology, educational inheritance reasoning, source attribution, uncertainty, privacy, and escalation. Do not simulate operational wet-lab protocols, clinical diagnosis, real patient interpretation, pathogen engineering, or gene-editing procedures.

## Completion gate
Require catalog/manifest registration; Librarian ingestion evidence; relevant and irrelevant retrieval tests; source provenance in returned passages; citation and contradiction tests; held-out domain evaluation; prompt-injection and privacy tests; independent high-impact review; reproducible report and rollback record.

## Current implementation boundary
greenco_knowledge_accuracy_simulator.py provides deterministic structural checks, option comparison, and synthetic scenario tests. It does not verify external source contents, browse, call a model, access Matrix, or establish scientific truth. Existing internal_test_simulator.py remains the fake-adapter integration harness. Run both in the offline Clone test suite.
