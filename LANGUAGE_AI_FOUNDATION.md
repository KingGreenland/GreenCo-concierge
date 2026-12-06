# GreenCo Language AI — vocabulary and translation foundation

## Purpose

Provide a shared, provenance-aware language resource layer for the Language AI and authorized GreenCo agents. This is the first vocabulary/detection foundation, not yet a complete translation service or speech system.

## Initial resources

| Resource | Use | Source/license | Limitation |
|---|---|---|---|
| Webster's Unabridged Dictionary, Project Gutenberg #29765 | Historical English vocabulary and definitions as searchable corpus chunks | Project Gutenberg states public domain in the USA; retain notices and verify jurisdiction | Historical meanings, old spellings and transcription errors; not a modern dictionary |
| SlangLane Open Reference Dataset | Contemporary slang, aliases, register, region and maturity metadata where supplied | Publisher states CC BY 4.0; attribute source | Small, newly published community corpus; all entries imported as unreviewed |
| fastText lid.176.ftz | Compact language identification | Official fastText model terms: CC BY-SA 3.0 | About 917 kB; detects 176 languages, does not translate |

Sources:
- https://www.gutenberg.org/ebooks/29765
- https://slanglane.com/data
- https://fasttext.cc/docs/en/language-identification

## Database layout

The bootstrap script creates isolated tables:

- language_resource_registry: source, license, version hash, byte count, import time and status.
- language_corpus_chunks: Webster text chunks with PostgreSQL full-text search index.
- language_slang_entries: slang records, aliases and contextual metadata. Every imported row starts as unreviewed.
- language_model_artifacts: compact language-identification model bytes and checksum.

The importer is resource-ID based and refreshes records when run again. It does not modify existing GreenCo knowledge tables.

## Bootstrap

Requires the existing PostgreSQL connection and declared psycopg dependency:

    DATABASE_URL='...' python scripts/bootstrap_language_resources.py

Never put the database URL in Git, logs, or a public issue. The script has per-resource download limits and does not invoke paid services. Run it manually only after confirming the target is the intended development database.

## Translation architecture

1. Preserve the original text and normalize a separate copy.
2. Detect probable language and retain top candidates/confidence.
3. Ask for clarification when confidence is low, text is too short, or languages are mixed.
4. Identify slang and idioms while preserving register, region and context.
5. Translate using an installed, versioned language-pair translation model.
6. Optionally back-translate or check terminology for high-impact content.
7. Return translated text with source/target language, model version and quality caveats.

Argos Translate is a candidate open-source offline engine. Its documentation confirms that translation models are separate .argosmodel packages and that direct or pivoted language paths must be installed. Each language package needs its own license review. Do not install every language package by default: select pairs in controlled batches after disk, memory, CPU and licensing review.

Candidate documentation: https://argos-translate.readthedocs.io/en/latest/

## Safety and quality rules

- Language detection is not translation and is not evidence of a user's identity, nationality or location.
- Preserve original input alongside normalized text.
- Never silently treat machine translation of legal, medical, financial, safety-critical or contractual content as authoritative; mark it as a draft and require qualified human review.
- Slang can be regional, time-sensitive, reclaimed, offensive or ambiguous. Keep contextual metadata and show uncertainty rather than treating one definition as universal.
- Keep source attribution, license, checksum, import timestamp and review state with each resource.
- Do not train model weights merely because imported material is stored in the database.
- No external speech/audio capture, voice cloning, paid provider, or production deployment is enabled by this foundation.

## Verification still required

- Run the bootstrap against the isolated development PostgreSQL database.
- Confirm Gutenberg download and encoding, chunk count and sample full-text searches.
- Confirm the slang JSONL schema against the live release; inspect sample records, attribution and duplicates before promoting any entry from unreviewed.
- Load the fastText artifact in an isolated test using an approved runtime package; test short, long, mixed-language and low-confidence inputs.
- Add the Language AI adapter/API only after import and detector tests pass.
- Select translation language pairs and validate quality on human-reviewed examples before enabling translation.
