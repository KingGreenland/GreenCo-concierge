# Clone Language Catalog — Matrix Index Overview

**Catalog version:** greenco-clone-language-catalog/1.1.0  
**Lifecycle:** draft_only_not_released  
**Profiles:** 36 total — 29 human-language locales and 7 programming, markup, or data profiles.

## Important capability boundary

These records are draft reference profiles, not proof of fluency, a translation engine, or installed agent capability. Each human-language profile requires native-speaker review before release. Actual free-form writing, translation, and localization require a configured model provider and explicit per-request approval for external processing and any usage cost. Sensitive material must not be sent to that provider.

## Human-language profiles

| Display name | Package ID | Locale | Script | Direction |
|---|---|---|---|---|
| English (United States) — Plain Language Baseline | `en-us` | en-US | See profile | See profile |
| Arabic (Modern Standard) — Localization Profile | `ar` | ar | Arabic | rtl |
| Bengali — Localization Profile | `bn` | bn-BD | Bengali | ltr |
| Chinese (Simplified) — Localization Profile | `zh-hans` | zh-Hans | Simplified Chinese | ltr |
| Chinese (Traditional) — Localization Profile | `zh-hant` | zh-Hant | Traditional Chinese | ltr |
| Dutch — Localization Profile | `nl` | nl-NL | Latin | ltr |
| English (United Kingdom) — Localization Profile | `en-gb` | en-GB | Latin | ltr |
| French — Localization Profile | `fr` | fr-FR | Latin | ltr |
| German — Localization Profile | `de` | de-DE | Latin | ltr |
| Greek — Localization Profile | `el` | el-GR | Greek | ltr |
| Hindi — Localization Profile | `hi` | hi-IN | Devanagari | ltr |
| Indonesian — Localization Profile | `id` | id-ID | Latin | ltr |
| Italian — Localization Profile | `it` | it-IT | Latin | ltr |
| Japanese — Localization Profile | `ja` | ja-JP | Japanese scripts | ltr |
| Korean — Localization Profile | `ko` | ko-KR | Hangul | ltr |
| Persian (Farsi) — Localization Profile | `fa` | fa-IR | Perso-Arabic | rtl |
| Polish — Localization Profile | `pl` | pl-PL | Latin | ltr |
| Portuguese (Brazil) — Localization Profile | `pt-br` | pt-BR | Latin | ltr |
| Portuguese (Portugal) — Localization Profile | `pt-pt` | pt-PT | Latin | ltr |
| Russian — Localization Profile | `ru` | ru-RU | Cyrillic | ltr |
| Spanish (Spain) — Localization Profile | `es-es` | es-ES | Latin | ltr |
| Spanish (Mexico) — Localization Profile | `es-mx` | es-MX | Latin | ltr |
| Swahili — Localization Profile | `sw` | sw-KE | Latin | ltr |
| Thai — Localization Profile | `th` | th-TH | Thai | ltr |
| Turkish — Localization Profile | `tr` | tr-TR | Latin | ltr |
| Ukrainian — Localization Profile | `uk` | uk-UA | Cyrillic | ltr |
| Urdu — Localization Profile | `ur` | ur-PK | Perso-Arabic | rtl |
| Vietnamese — Localization Profile | `vi` | vi-VN | Latin | ltr |
| Hebrew — Localization Profile | `he` | he-IL | Hebrew | rtl |

## Programming, markup, and data profiles

- **Python Language Reference Profile** — `python` (programming)
- **JavaScript / ECMAScript Reference Profile** — `javascript` (programming)
- **HTML Semantic Markup Reference Profile** — `html` (markup)
- **CSS Presentation Reference Profile** — `css` (markup)
- **SQL / PostgreSQL Query Reference Profile** — `sql` (programming)
- **JSON Data Interchange Reference Profile** — `json` (data)
- **Markdown Documentation Reference Profile** — `markdown` (markup)

## Shared preservation rules

- Preserve names, numbers, dates, units, negation, and source citations.
- Separate verified facts, assumptions, uncertainty, and recommendations.
- Use accessible wording and explain acronyms.
- Do not silently alter legal, technical, medical, financial, or safety-critical meaning.
- Require qualified review for high-impact localization.
- Keep code as a separate source artifact; do not store code fences in agent memory or reasoning summaries.

## Source of truth

The structured, versioned package definitions and conformance examples are in `data/clone_language_catalog_v1.json`. The writing workflow is in `knowledge/languages/writing-and-language-workflows.md`; supporting standards are indexed in the same folder.

This overview is intended for the GreenCo Knowledge Matrix. The existing Matrix indexer scans supported files under `knowledge/`, including `knowledge/languages/`. A Matrix indexing run and read-back verification are still required before these materials can be called installed in the live Matrix.
