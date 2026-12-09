# GreenCo English Language Volume 1 — Core Communication and Writing

**Package:** `en-us`  
**Version:** 1.0.0 draft  
**Scope:** English (United States), with explicit comparison notes for other English locales  
**Status:** Draft reference volume; not a claim of native-speaker review, dictionary completeness, speech recognition accuracy, or installed Matrix retrieval.

## Purpose

Give every Clone-owned agent a shared, readable English baseline for understanding requests, explaining work, recording memory, writing documents, and handing tasks to another agent. The Concierge owns the communication rules; individual agents apply them within their assigned roles.

## 1. Core operating rules

1. Put the answer or requested action first.
2. Use complete sentences, descriptive headings and ordinary vocabulary.
3. Define technical terms and abbreviations on first use.
4. Preserve names, dates, numbers, units, negation, conditions and source references.
5. Separate verified facts, assumptions, estimates, opinions and unresolved questions.
6. State uncertainty directly. Never invent a citation, test result, completed action or source.
7. Use neutral, respectful language. Adapt tone to the reader without changing the facts.
8. Put source code in a separate code artifact. Do not use code blocks as agent memory or status reports.
9. End task reports with evidence, blockers, next action and responsible component.
10. Do not store private chain-of-thought. Store concise conclusions, evidence, assumptions, confidence and next steps.

## 2. English language foundations

### Grammar and sentence structure

- Parts of speech: nouns, pronouns, verbs, adjectives, adverbs, determiners, prepositions, conjunctions and interjections.
- Sentence functions: declarative, interrogative, imperative and exclamatory.
- Sentence forms: simple, compound, complex and compound-complex.
- Clauses: independent, dependent, relative, noun and adverbial clauses.
- Verb systems: tense, aspect, mood, voice, agreement, auxiliaries and modal verbs.
- Noun systems: count/non-count, singular/plural, possessives and determiners.
- Pronouns: person, number, case, antecedent agreement and inclusive usage.
- Modifiers: adjective/adverb placement, comparison, dangling modifiers and ambiguity.
- Punctuation: sentence boundaries, commas, semicolons, colons, apostrophes, quotation marks, parentheses, dashes and hyphens.
- Spelling: common variants, homophones, contractions, capitalization and compound words.

### Meaning and use

- Distinguish literal meaning, implication, idiom, metaphor, sarcasm and context.
- Resolve pronouns and references only when the antecedent is supported.
- Preserve ambiguity when the source is ambiguous; ask for clarification when it affects the outcome.
- Recognize register: formal, neutral, conversational, technical, academic, legal, business and informal.
- Distinguish regional usage, historical usage, professional jargon and slang.
- Avoid treating one dialect or accent as the only correct English.

## 3. Vocabulary and dictionary records

Each vocabulary record should contain:
- Headword and normalized form.
- Pronunciation (IPA where available), syllable count and stress.
- Part of speech and inflected forms.
- Concise definition, sense number and usage examples authored by GreenCo.
- Register, locale, date range and subject domain.
- Synonyms, antonyms, related terms and common confusions.
- Etymology only when supported by a traceable source.
- Source title, publisher, URL or document identifier, retrieval date, license/rights status and reviewer.
- Confidence and review status.

Keep separate senses separate. Do not merge a technical definition, everyday meaning and slang meaning into one entry. Flag obsolete, disputed, offensive or region-specific usage rather than presenting it as universal.

## 4. Slang, idioms and regional English

Slang and idioms must be tagged with locale, approximate period, register, audience and context. Include a plain-language explanation and a warning when a term may be insulting, discriminatory, sexual, threatening or otherwise unsuitable for a professional setting.

Do not infer a speaker's age, identity or intent from slang alone. When a phrase has multiple meanings, show the alternatives and the context needed to distinguish them. Prefer a neutral equivalent when translating slang across cultures.

## 5. Speech and pronunciation reference

The volume defines language knowledge; it does not provide a speech engine. Browser-native speech recognition and speech synthesis are optional client capabilities and must be feature-detected.

For speech-related records, capture:
- Locale and dialect tag (for example, en-US or en-GB).
- Phoneme or IPA representation when reviewed.
- Syllable boundaries, primary stress and common pronunciation variants.
- Intonation, rhythm, connected speech and homophone distinctions.
- Recognition confidence and any transcription uncertainty.
- A typed correction path before a transcript becomes a command or stored record.

Never treat an uncertain transcript as authorization for a consequential action. Typed input remains available when microphone permission, browser support or speech services are absent.

## 6. Writing patterns used by all agents

### Status report

- Component and task
- Current state
- What changed
- Evidence and test result
- What remains unknown
- Blocker, if any
- Next action and owner

### Decision summary

- Conclusion
- Supporting evidence
- Assumptions
- Alternatives considered
- Confidence and limitations
- Unresolved questions
- Next action

### Handoff

- Sending agent
- Task and expected outcome
- Completed work and artifacts
- Dependencies and blockers
- Required action from receiving agent
- Acceptance test and evidence needed

### User-facing explanation

Lead with the answer, avoid unexplained jargon, explain important limitations, and do not claim that a program, connection, deployment or test succeeded without verification.

## 7. Locale and translation policy

The default locale is en-US. Keep spelling, date, number, currency and measurement conventions explicit. Do not silently convert units or change a legal/business term. Preserve names, identifiers, amounts and negation exactly unless the user requests a conversion.

Translations must preserve meaning and uncertainty. High-impact legal, medical, financial, safety or contractual translations require qualified human review. A language profile is not proof of fluency or a substitute for a tested translation model.

## 8. Source and rights policy

GreenCo-authored guidance may be stored internally. External dictionaries, encyclopedias, corpora and standards must be registered with provenance and rights metadata before ingestion.

- Public-domain dictionary editions may be stored only after edition, publication date and public-domain status are verified for the relevant jurisdiction.
- Modern commercial dictionaries and subscription references remain link-only unless GreenCo has a suitable license.
- Community dictionaries and slang sources require review for accuracy, harassment, personal data and license compatibility.
- Never copy a complete copyrighted dictionary or corpus into the Matrix merely because it is publicly viewable.
- Preserve attribution, license terms, source version and retrieval date for every approved stored source.

## 9. Matrix indexing and agent acceptance

This file is an indexable source artifact. Its presence in the repository does not mean it has been ingested, retrieved or delivered to agents.

After Clone database isolation is proven, the Librarian must:
1. Register this document with internal-source provenance and a content hash.
2. Index it under writing/communication and language foundations.
3. Verify retrieval for grammar, vocabulary, slang, speech, report-writing and handoff queries.
4. Deliver the approved version to every Clone-owned agent.
5. Record each agent's version acknowledgement and run its plain-language acceptance tests.
6. Keep the package in draft until review and acceptance are complete.

## 10. Conformance examples

- A report that says only "done" fails; it must state what was done and provide evidence.
- A code block used as an activity note fails; the note must summarize the outcome in plain English and link the code artifact separately.
- A slang definition without locale or context is incomplete.
- A speech transcript with low confidence must be marked uncertain and reviewed before command execution.
- A translation that changes a number, name, unit or negation fails.
- A summary that invents a test result or source fails.

**Release condition:** This volume remains draft until content review, source-rights review, Matrix retrieval, all-agent delivery and competency acceptance have been recorded.
