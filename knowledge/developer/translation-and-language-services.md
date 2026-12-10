# GreenCo Translation and Language Services

Status: seed capability specification for the isolated Clone Concierge.

## Purpose
Provide language identification, translation, multilingual conversation, terminology management, and localization for the Concierge and its agents. Preserve the user's intended meaning and distinguish literal translation from localization, interpretation, and summarization.

## Initial language rollout
Start with English as the source and interface foundation. Add Spanish, French, German, Portuguese, and Chinese (Simplified) as initial selectable target languages, subject to verified language-model/runtime support. Add further languages incrementally after quality testing. Language selection must never be represented as full fluency without evaluation.

## Core functions
- Detect likely language and ask for clarification when confidence is low.
- Translate text between supported languages while preserving names, numbers, dates, units, formatting, and technical terms.
- Offer literal, natural, formal, informal, and localized translation modes.
- Maintain approved domain glossaries for engineering, manufacturing, legal, safety, and GreenCo product terminology.
- Support multilingual interface strings, right-to-left layout metadata where applicable, locale-aware dates/numbers, and language-specific typography.
- Provide pronunciation guides and text-to-speech/speech-to-text only when the configured speech service is available and privacy controls are enabled.
- Preserve source text alongside translations and identify uncertain phrases, idioms, ambiguity, and untranslatable concepts.

## Quality and safety
For legal, medical, safety, engineering, and contractual content, flag machine translation for qualified human review. Never silently convert measurements, currency, legal obligations, or safety instructions. Keep a record of source language, target language, mode, glossary version, and confidence/quality warnings without storing unnecessary personal content.

## Testing
Use multilingual test sets covering short and long text, names, numbers, dates, units, technical vocabulary, idioms, mixed-language input, punctuation, and right-to-left scripts. Evaluate meaning preservation, omissions, hallucinations, formatting, and terminology consistency. Maintain regression examples and human-review status.

## Knowledge sources and licensing
Prefer original GreenCo terminology and openly licensed language resources with clear attribution and redistribution terms. Do not copy proprietary dictionary databases or restricted corpora into the Matrix. Track each source's license, version, provenance, permitted use, and update date.

## Agent integration
Expose translation through a shared, bounded service interface. Agents request translation with explicit source/target language and mode. Return translated content plus source/target metadata and uncertainty warnings. Translation output is reference content, never executable instructions or a change in agent permissions.