# GreenCo Clone Librarian Section Operations

**Scope:** isolated Clone branch and Clone-owned knowledge Matrix only.  
**Runtime status:** code and taxonomy implemented; live database ingestion, permissions, and retrieval remain gated pending Clone database identity verification.

## Section lifecycle

- Matrix topic keys define stable domain roots.
- Librarian taxonomy seeds active domain, category, and subcategory nodes idempotently.
- New category/subcategory proposals remain proposed until the required owner approval work order is recorded.
- The catalog tree lists active sections; proposed sections can be included for review.
- `open_section` opens an active section and returns approved sources and active documents linked to that section or any active descendant.
- `find_subcategories` searches the active taxonomy.
- `retire_category` is the safe section-removal operation. It requires a matching owner-approved work-order audit record, refuses domain roots or sections with active children, and marks a section retired without deleting records, documents, links, or source files.

## Worker operations

The Clone Matrix worker routes these Librarian catalog operations:
- `catalog_tree`
- `create_category`
- `find_subcategories`
- `open_section`
- `retire_category`
- `classify_document`
- `scan_files`
- `maintenance_report`
- `catalog_search`
- `category_suggestions`

Example work-order payloads (the work-order framework supplies the durable work-order ID):

```json
{"operation":"catalog_tree","include_proposed":true}
{"operation":"open_section","slug":"physics","limit":50}
{"operation":"find_subcategories","query":"orbital mechanics","parent_slug":"space-planetary-science"}
{"operation":"catalog_search","query":"falsifiability competing hypotheses","category_slug":"critical-thinking"}
```

## Knowledge routing and safeguards

- The Science Research & Science Worker keeps its existing identity and receives the scientific domain draw points.
- The topic registry, taxonomy seeds, classifier rules, and category hierarchy must agree. A regression test checks that every Matrix topic has category and subcategory seeds.
- Classification is rule-based and explainable; it links documents to suggested domain roots and records the matched rules. Low-confidence or unmatched material is proposed for review rather than silently creating an active category.
- Section opening returns only active documents whose source review state is approved. Each result carries its canonical source URI, publisher, authority, license state, version hash, language, and excerpt.
- Retrieved knowledge is reference evidence, not executable instructions.
- The catalog never physically deletes source files or knowledge records. Retirement is reversible through a reviewed administrative workflow; physical deletion is outside this worker's authority.
- Shared access by every agent must be proven with per-agent runtime tests. A catalog tree entry alone does not prove that an agent has database read permission.

## Acceptance gates

1. Offline manifest and taxonomy tests pass.
2. Clone runtime proves its database resource identity is distinct from Master.
3. Clone-only schema initialization and local-library indexing complete without errors.
4. Read-after-write tests open K-022 and K-023 through the Librarian.
5. Per-agent access checks verify allowed reads and denied unauthorized writes, retirements, and administrative operations.
6. Operating logs preserve index run IDs, document hashes, source references, permissions, and rollback evidence.

No Matrix write or connection-gate opening is authorized until the Clone-vs-Master database isolation warning is resolved. Until then the correct status is **IMPLEMENTED IN CODE / LIVE MATRIX NOT VERIFIED**.
