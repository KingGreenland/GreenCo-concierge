# GreenCo Clone Language Library

This directory contains internally authored language-learning references and a registry of official external source pointers. The references are designed for retrieval by the Clone Librarian and specialist agents.

## Scope

The library covers:
- Human language communication, writing, localization, and accessibility.
- Programming languages, markup, data formats, and query languages.
- Technical and business writing.
- Language identification, translation quality, terminology, and conformance testing.

## Source and rights policy

The internal guides are GreenCo-authored reference material. Official external standards and documentation are registered in `../external-source-metadata.json` as `link_only` and `pending`. External source bodies have not been downloaded or copied into this repository. The Librarian must preserve provenance and rights review before storing external content or using it for training.

## Package lifecycle

A package begins as a draft, moves through research and validation, requires explicit approval, and may then be released. A file being present in this directory does not mean it is installed in an agent or released through the Matrix.

## Current language coverage

See:
- `english-language-volume-1.md` — shared English (US) writing, vocabulary, slang, speech and agent-reporting reference
- `human-language-foundations.md`
- `programming-language-foundations.md`
- `technical-writing-style-guide.md`
- `writing-and-language-workflows.md`
- `language-acceptance-test-catalog.md`

The shared language catalog now contains 36 draft profiles: 29 human-language locales and 7 programming, markup, and data-language profiles. The locale set includes English (US/UK), Spanish (Spain/Mexico), Portuguese (Brazil/Portugal), Chinese (Simplified/Traditional), Arabic, Bengali, Dutch, French, German, Greek, Hebrew, Hindi, Indonesian, Italian, Japanese, Korean, Persian, Polish, Russian, Swahili, Thai, Turkish, Ukrainian, Urdu, and Vietnamese. These are reference profiles with illustrative examples, not a translation engine or evidence of fluency; native-speaker review is required before release. The registry currently has an in-memory prototype only. Durable Clone Matrix storage, agent delivery, installation acknowledgements, and competency results remain pending the independently verified Clone database boundary.


## Matrix index overview

- `catalog-overview.md` — concise index of all 36 draft language profiles, their locale/package identifiers, lifecycle caveats, and the source-of-truth catalog.
- `clone-language-catalog.json` — complete structured catalog copy (36 packages, examples, conformance checks, provenance, and compatibility metadata) staged under `knowledge/` so the existing Matrix indexer can ingest it.
