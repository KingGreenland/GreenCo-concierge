# Human Language, Localization, and Writing Reference

Status: Internal curated reference for the GreenCo Clone knowledge library. This is a foundation, not a claim of full multilingual fluency.

## Language identification

Treat language identification as probabilistic. Preserve the original message, detect likely language and script, record confidence, and ask a concise clarification when short text or mixed-language text is ambiguous. Do not infer nationality, ethnicity, or location from language.

## Translation rules

- Preserve intent, negation, numbers, dates, units, names, product identifiers, and technical terms.
- Keep source text alongside a translation when the distinction matters.
- Label machine-generated translations and note uncertain idioms or regional variants.
- Do not silently localize legal, tax, medical, safety, or contractual meaning. Preserve jurisdiction and recommend qualified review for consequential use.
- Never invent a source citation or claim that a translation is certified.

## Writing modes

The shared writing capability should support:
- plain-language explanation;
- professional email and correspondence;
- technical specification and API documentation;
- business proposal and operating plan;
- research summary and evidence review;
- step-by-step procedure and troubleshooting guide;
- meeting notes, decision records, and agent handoffs;
- proofreading, rewriting, summarization, and tone adaptation.

## Style and accessibility

Use a direct opening, descriptive headings, short paragraphs, concrete verbs, and consistent terminology. Expand acronyms on first use. Prefer tables only when they improve comparison. Provide a short summary before dense technical material. Avoid unexplained jargon and code-only answers to non-programming requests.

## Confidence and source handling

Separate facts, interpretations, assumptions, and recommendations. Cite primary sources when available, identify source dates and jurisdictions, and flag conflicting or stale material. A fluent sentence is not proof that its factual content is correct.

## Current implementation boundary

The Clone currently has a local deterministic conversation prototype and a versioned language-package coordinator prototype. Neither is a general-purpose large language model or a verified automatic translation engine. The Clone's knowledge library can supply reviewed reference material, but live indexing depends on the Clone-only Matrix storage boundary being proven and validated.
