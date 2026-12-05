# GreenCo Knowledge Population Checkpoint

**Work order:** GKG-2026-12-05-DEV-001  
**Checkpoint time:** 2026-12-05 23:15 UTC  
**Branch:** `feature/concierge-evolution-coordinator`  
**Latest code revision at checkpoint:** `5fb4557878acf9d940cd3bde15006dd645f19673`  
**Target:** isolated Render test service only  
**Production:** untouched

## Verified before this checkpoint

- Isolated test service: `greenco-concierge-evolution-test`, service ID `srv-dc9j8jou01pc73a9sa10`.
- Render health requests returned HTTP 200.
- A controlled bootstrap run indexed 27 internal Markdown guides, adding 146 chunks with zero indexing errors.
- Matrix report after that run: 74 sources, 32 documents, 193 chunks, 27 approved sources, 47 pending sources.
- External source manifest: 47 official-source metadata records registered; all remain `link_only`, `pending`, and `content_stored=false`. No external source bodies were downloaded.
- Taxonomy: 20 domains and 80 starter categories.
- Agent draw-point smoke: 7/7 registered identities returned bounded results. The test deployment identity is a test environment role, not an independent model or worker.
- Subject retrieval smoke: 20/21 passed. Database engineering returned zero results and requires a better acceptance query or content coverage.
- Catalog diagnostics: 4 uncategorized document records, 3 proposed categories, 1 JSON metadata file marked unsupported by the text-file registry. No files were deleted or moved.
- Bootstrap was subsequently switched off. The daily maintenance scan is a best-effort thread inside the web-service process, not a separate always-on monitor service.

## Current code additions

- `researched-subject-source-register.md`: original GreenCo subject baseline across web research, software/AI engineering, web design, system administration, networking, databases, business, law/IP/licensing, safety, research, and GreenCo manufacturing.
- `external-source-metadata.json`: 47 rights-gated official source pointers.
- `greenco_ai_knowledge_draw_points.py`: seven registered AI identities, topic assignments, starter queries, and bounded reference retrieval.
- `ai-agent-knowledge-draw-points.md`: role assignments and evolution acceptance gates.
- `tests/test_greenco_ai_knowledge_draw_points.py`: draw-point and safe-fallback tests.
- `greenco_knowledge_bootstrap.py`: metadata registration without external downloads; corrected database retrieval probe; now also includes an idempotent 21-item subject research queue.
- `tests/test_knowledge_bootstrap.py`: tests for rights-gated source metadata and research queue setup.

## CI evidence

- Revision `584ab903afab937e6226ab52ae577dc87bebb48d`: regression suite passed after fixing a test-adapter compatibility failure; conversation AI suite passed.
- Revision `98ece30abb360ad5fa40c41cc0f2bbeb5fd00cd2`: regression suite and conversation AI suite passed; disposable member acceptance and PR CodeQL/browser checks were still running at last check.
- Revisions `fb7fc3e...` and `5fb4557...` add the research queue; their CI results are pending at checkpoint time.

## Next steps after interruption

1. Check push and PR CI for `5fb4557878acf9d940cd3bde15006dd645f19673`; fix any failures before deploying.
2. Deploy only to the isolated test service after CI passes.
3. Enable the one-time bootstrap only on the exact test service, verify that 21 subject tasks are created idempotently, verify 21/21 subject retrieval probes, then disable bootstrap again.
4. Review the four uncategorized documents and three proposed categories; correct duplicate/old-version records without deleting source evidence.
5. Add agent-specific retrieval acceptance tests and, if safe, wire each draw point into the appropriate AI module on demand. Do not multiply per-message database queries unnecessarily.
6. Continue subject research in small batches. The 21 database tasks are queued for a future worker; no durable research worker has yet been verified as running.
7. External downloads remain disabled until rights, source terms, allowlist, file validation, malware quarantine, and isolated parsing are implemented and reviewed.
8. Production deployment, purchases, paid upgrades, legal filings, customer charges, and payouts remain outside this work order.

## Interruption recovery

Resume from this file and the latest Git commit. Check the test service health and latest deployment before continuing. Do not rerun bootstrap until the exact test service and explicit switch are confirmed. Do not claim full subject completion until sourced content, indexing, retrieval, agent task tests, and runtime access are all evidenced.


## Later continuation update — 2026-12-05 23:13 UTC

- Expanded the official source manifest from 47 to 53 records with Pennsylvania corporation/tax, Pennsylvania DEP clean-water, EPA NPDES, OSHA 29 CFR 1910.147, PostgreSQL EXPLAIN, and NIST CSWP 50 (November 2026) sources. These remain metadata-only, link-only, pending rights review.
- Added verified source-backed research notes to the main register and to the business administration, legal/IP, industrial safety/environmental, and database performance guides.
- Added a 21-item idempotent subject research queue to the test-only bootstrap code, including a Pennsylvania-specific legal research task. This queue has **not yet been populated in the live database**; the next approved bootstrap run must verify it.
- Corrected the database subject smoke query to target PostgreSQL full-text search, indexes, and query plans.
- Regression CI on the 02f6 revision failed only because the test expected 47 sources after the manifest had been expanded to 53. The assertion was corrected. No other failure was reported in that run.
- Added non-destructive source-document version handling: older content hashes from the same source are marked superseded, not deleted; re-ingesting a prior hash reactivates that version. Added a unit test.
- Latest branch head: `cade65eca95ae8f8318c8d152810f41dc03c88dd`.
- Latest push CI for that head was queued at the time of this update. Do not deploy until the regression suite passes.
- Latest verified Render metrics before these code-only changes showed approximately 0.45% CPU and about 94 MB memory on the sampled test instance; health requests were returning 200. These are point-in-time observations, not a continuous alerting guarantee.
