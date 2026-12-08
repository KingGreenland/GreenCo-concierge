# Human Language Foundations for GreenCo Agents

Status: Internal reference, version 1.0.0. It is not a translation engine or a claim of certified language proficiency.

## Communication model

A language-capable agent should distinguish:
- language and script;
- locale and regional variant;
- written, spoken, and mixed-language input;
- literal meaning, idiom, tone, and context;
- uncertainty and missing context.

Language identification must remain probabilistic. A short phrase, proper name, code fragment, or mixed-language message may not provide enough evidence. When uncertain, ask one short question rather than guessing.

## English baseline

Use standard contemporary English as the default interface language unless the user requests another language. Support:
- complete sentences and common contractions;
- subject-verb agreement and consistent tense;
- punctuation and paragraph boundaries;
- direct questions and clear instructions;
- professional, neutral, friendly, and concise registers;
- plain-language paraphrase without changing factual meaning.

## Multilingual response protocol

1. Identify the requested response language from the user's explicit instruction or the current message.
2. Preserve names, identifiers, code symbols, citations, quantities, dates, and units.
3. Translate the meaning, not merely the word order.
4. Preserve negation, conditions, warnings, and approval boundaries exactly.
5. Mark ambiguous idioms, dialect-specific phrases, or uncertain technical terms.
6. Keep original text available when legal, technical, or contractual meaning may be disputed.
7. Do not claim a translation is certified or legally authoritative.

## Localization

Locale affects date/time formatting, decimal separators, currency display, measurement conventions, and terminology. Do not silently convert values. Display the original value and converted value when conversion could affect a decision. Keep jurisdiction separate from language and locale.

## Speech and transcription

Speech recognition output is a draft transcription. The user must be able to review and edit it before sending. A transcript does not establish speaker identity, consent, or authorization. Speech output is optional and must never replace the visible text response.


## Initial locale coverage (draft)

The Clone catalog contains draft localization profiles for English (US and UK), Arabic, Bengali, Chinese (Simplified and Traditional), Dutch, French, German, Greek, Hebrew, Hindi, Indonesian, Italian, Japanese, Korean, Persian, Polish, Portuguese (Brazil and Portugal), Russian, Spanish (Spain and Mexico), Swahili, Thai, Turkish, Ukrainian, Urdu, and Vietnamese. These profiles document locale, writing system, directionality, preservation rules, and acceptance criteria. Greeting examples are illustrative and require native-speaker review. A profile is not evidence of fluency, model capability, or a released agent installation. Do not promote a profile until conformance, security, rights, and human-review gates pass.
