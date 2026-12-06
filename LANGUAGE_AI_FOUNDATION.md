# GreenCo Language AI — shared Knowledge Matrix foundation

## Purpose

Provide vocabulary, slang context and language identification to the Language AI and authorized GreenCo agents through the existing GreenCo Knowledge Matrix and Librarian. This is a resource foundation, not yet a complete translation service or speech system.

## Initial resources

| Resource | Use | Source/license | State and limitation |
|---|---|---|---|
| Webster's Unabridged Dictionary, Project Gutenberg #29765 | Historical English vocabulary, spelling and definitions | Project Gutenberg states public domain in the USA; retain notices and verify jurisdiction | Importer is prepared to register it as approved, provenance-linked matrix documents/chunks. Historical text, not a modern dictionary. |
| SlangLane Open Reference Dataset | Contemporary slang, aliases, register, region and maturity metadata where supplied | Publisher states CC BY 4.0; retain attribution and release metadata | Importer validates and stages it as pending review; not searchable by agents until human approval. No live import is yet confirmed. |
| fastText lid.176.ftz | Compact language identification | Official fastText terms: CC BY-SA 3.0 | Importer stores it as a model artifact linked to a matrix source; runtime inference requires the compatible fastText package and verified import. |

Sources:
- https://www.gutenberg.org/ebooks/29765
- https://slanglane.com/data
- https://fasttext.cc/docs/en/language-identification.html

## Storage architecture

There is one GreenCo knowledge database, not a separate Language AI database.

- `knowledge_sources` is the provenance, license, version and review registry.
- `knowledge_documents` and `knowledge_chunks` hold approved textual material and searchable chunks.
- Webster is stored through `greenco_knowledge_matrix.register_source()` and `ingest_document()`.
- `knowledge_model_artifacts` is a small extension table in the same database for binary models that are not text documents. Each model is linked to a source record and checksum.
- `knowledge_resource_staging` is a same-database quarantine/staging table for downloaded source material awaiting human review. Staged material is not exposed to normal matrix search.
- The Librarian remains the intake and retrieval coordinator. Language AI consumers retrieve approved material through the existing matrix search interface.

Large Gutenberg text is split into documents below the Knowledge Matrix per-document size limit. The matrix performs its existing chunking, full-text indexing, provenance and audit logging. The importer does not create separate dictionary, slang, or language-ID databases.

## Language AI matrix adapter

`language_ai/matrix_adapter.py` provides:
- `lookup_vocabulary()`: uses source-scoped shared matrix search for Webster.
- `lookup_slang()`: uses source-scoped shared matrix search for SlangLane; pending slang material remains invisible to search.
- `detect_language()`: loads the approved, checksum-verified fastText artifact from the same database and returns language-code candidates with confidence. It explicitly does not translate or infer identity/location.

The detector requires the compatible Python fastText runtime package. That package is not yet enabled as a production dependency, and no inference result is claimed until the model has been imported and runtime tests pass. This adapter is a library component; wiring it into a live Concierge/Language AI conversation route remains a later integration step.

## Bootstrap

Run only inside an isolated development runtime using its intended database connection:

    python scripts/bootstrap_language_resources.py

The script downloads resources with per-resource size limits, validates the slang JSONL shape, initializes the existing Knowledge Matrix schema, and writes only to that database. It does not accept database credentials as command-line arguments, print secrets, install a paid provider, train model weights, or change production.

Before running it, verify that the target database is isolated from production. The existing Render test service and production service both have a `DATABASE_URL` variable, and the available read-only database query interface is blocked by the database's empty external IP allowlist. The database identity/separation is therefore not yet independently verified; no import should be run until this is resolved or a separately isolated schema/database is established and checked.

The SlangLane dataset is staged as `awaiting_review`. The publisher's page states CC BY 4.0 and describes 1,320 entries in the listed daily release; linked external source material is not automatically relicensed. Human review must verify release, attribution, schema and contextual quality before the resource is promoted into searchable documents.

## Translation architecture

1. Preserve original text and normalize a separate copy.
2. Detect probable language and retain top candidates and confidence.
3. Ask for clarification when confidence is low, text is too short, or languages are mixed.
4. Identify slang and idioms while preserving register, region and context.
5. Translate using an installed, versioned language-pair translation model.
6. Optionally back-translate or check terminology for high-impact content.
7. Return translated text with source/target language, model version and quality caveats.

Argos Translate is a candidate offline engine. Its translation models are separate language-pair packages. Each package needs its own license and quality review. Do not install every language pair by default; select pairs in controlled batches after disk, memory, CPU and licensing review.

Candidate documentation: https://argos-translate.readthedocs.io/en/latest/

## Safety and quality rules

- Language detection is not translation and is not evidence of a user's identity, nationality or location.
- Preserve original input alongside normalized text.
- Machine translation of legal, medical, financial, safety-critical or contractual content is a draft and requires qualified human review.
- Slang can be regional, time-sensitive, reclaimed, offensive or ambiguous. Keep context and uncertainty; do not treat one definition as universal.
- Keep source attribution, license, checksum, import timestamp, version and review state with every resource.
- Do not train model weights merely because imported material is stored in the database.
- No external speech/audio capture, voice cloning, paid provider, or production deployment is enabled by this foundation.

## Verification still required

- Execute the importer only after development/production database separation is confirmed.
- Confirm Webster document/chunk counts and run sample full-text searches.
- Confirm the SlangLane staging record, release metadata, checksum and pending review state. Promote only after human review.
- Install or otherwise provide a compatible fastText runtime in the isolated test environment, then test short, long, mixed-language and low-confidence inputs.
- Wire the adapter into the Language AI runtime only after resource import and detector tests pass.
- Select translation language pairs and validate quality on human-reviewed examples before enabling translation.


## Canonical Librarian route — 2026-12-06

Language AI resource access now uses the shared Librarian interface rather than calling Knowledge Matrix text search directly:

- `librarian_orchestrator.retrieve_approved_source()` performs source-scoped text retrieval and writes an access-audit event.
- `librarian_orchestrator.retrieve_approved_model_artifact()` retrieves binary model artifacts only when the linked source is approved, storage-licensed, and checksum-valid; access is audited.
- `language_ai/matrix_adapter.py` delegates Webster/slang retrieval and fastText artifact access through those Librarian methods.
- Agent task retrieval continues through `librarian_orchestrator.draw_for_task()`, which uses the existing agent draw-point rules and creates an idempotent knowledge-gap request when no approved result is found.

These changes establish the logical route in source and add unit tests. They do not prove live database import, fastText inference, or a live Concierge chat integration. The new interface must pass CI and isolated integration tests before release.
