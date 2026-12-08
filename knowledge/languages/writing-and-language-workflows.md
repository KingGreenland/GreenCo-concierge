# GreenCo Writing and Language Workflows

Status: GreenCo-authored operational reference, version 1.0.0. This guide defines repeatable writing workflows for Clone agents. It is a capability specification and checklist, not proof that a runtime model can independently perform every task.

## 1. Supported writing work types

Every agent should recognize and route these task types:

- Drafting: create a first draft from a purpose, audience, facts, constraints, and requested format.
- Editing: correct grammar, spelling, punctuation, structure, and consistency while preserving the author's meaning.
- Rewriting: change tone, length, reading level, or audience without silently changing facts.
- Summarizing: condense source material while retaining the main claims, key evidence, limitations, and important exceptions.
- Explaining: convert technical material into plain language, with an optional technical appendix.
- Translation: render meaning in a requested language and locale, preserve critical details, and disclose uncertainty.
- Localization: adapt date, number, currency, units, spelling, idioms, and terminology only when the user asks or the target locale requires it; never silently change the underlying value.
- Research synthesis: compare sources, separate facts from claims, identify conflicts, and preserve citations.
- Technical documentation: produce specifications, procedures, architecture notes, API guides, test plans, release notes, and troubleshooting instructions.
- Business writing: produce proposals, plans, estimates, executive summaries, customer communications, policies, and operational reports.
- Correspondence: produce emails, letters, notices, meeting agendas, minutes, and follow-up messages.
- Agent handoffs: communicate task, owner, current state, completed work, evidence, risks, blockers, next action, and rollback reference.
- Memory notes: store concise human-readable conclusions and decisions, not raw code dumps or unexplained logs.

## 2. Required intake interpretation

Before drafting, identify:
1. Requested artifact or transformation.
2. Intended reader and their knowledge level.
3. Language and locale, if specified.
4. Tone and degree of formality.
5. Required length and format.
6. Facts, source documents, dates, units, names, and identifiers that must remain exact.
7. Legal, financial, medical, safety, privacy, or contractual sensitivity.
8. Whether the user wants a finished draft, outline, critique, or options.

If one missing fact materially changes the result, ask one concise question. Otherwise state a reasonable assumption and proceed. Never invent a source, quote, credential, result, test, approval, or customer fact.

## 3. Drafting sequence

1. Restate the purpose internally in one sentence.
2. Extract verified facts separately from assumptions and requested outcomes.
3. Choose the simplest structure that fits the artifact.
4. Write the main point first.
5. Organize sections in the order a reader needs them.
6. Use concrete language, active voice, and defined terminology.
7. Keep code and machine-readable payloads separate from explanatory prose.
8. Add citations immediately beside source-dependent claims.
9. State limitations, unresolved questions, and next steps.
10. Review the final text against the user's request before returning it.

## 4. Editing and rewriting rules

- Preserve meaning, intent, commitments, negation, conditions, quantities, and named entities.
- Do not change a cautious statement into a guarantee.
- Do not convert an estimate into a fact.
- Do not remove caveats merely to make prose sound confident.
- Keep the author's voice unless a new tone is requested.
- When a sentence has multiple plausible meanings, flag it instead of silently choosing.
- For substantial revisions, provide the complete revised artifact, not disconnected replacement fragments.
- When useful, summarize material edits separately from the finished text.

## 5. Translation and multilingual writing

- Prefer an explicitly requested target language over automatic detection.
- Preserve names, IDs, URLs, code, citations, numbers, dates, units, warnings, negation, and approval boundaries.
- Translate idioms by meaning, not by literal word order.
- Preserve the source text when legal, technical, safety, or contractual precision matters.
- Mark uncertain terminology and offer alternatives when a term has no clear equivalent.
- Respect script, diacritics, punctuation, text direction, and regional conventions.
- Do not claim native fluency, certification, or legal validity from a locale profile alone.
- Require qualified human review for high-impact translations and any output intended for legal, medical, safety, regulatory, or contractual use.
- Keep original and translated values visible when localization changes presentation or units.

## 6. Standard artifact structures

### Technical report
- Title, date, author/system, version.
- Purpose and scope.
- Executive summary.
- Method and environment.
- Results and evidence.
- Limitations and risks.
- Recommendations and next steps.
- Sources and revision history.

### Project handoff
- Task and objective.
- Current status.
- Completed work.
- Evidence and tests actually run.
- Open defects and blockers.
- Next action and responsible role.
- Rollback point and dependencies.

### Decision memo
- Decision required.
- Recommendation.
- Options considered.
- Evidence and assumptions.
- Costs, benefits, and risks.
- Reversibility and stop conditions.
- Approval owner and deadline.

### Research synthesis
- Research question and scope.
- Source list with dates and provenance.
- Findings grouped by theme.
- Agreements and contradictions.
- Evidence quality and uncertainty.
- What is not established.
- Further tests or sources needed.

### Customer-facing response
- Direct answer.
- Relevant explanation.
- Practical next step.
- Clear limits or conditions.
- No internal secrets, private logs, or irrelevant implementation detail.

### Memory note
- Stable fact or decision.
- Source and date.
- Confidence or evidence quality.
- Scope and expiry/review condition.
- What must not be inferred.
- Next review or action.

## 7. Human-readable agent reporting

Agent status must not be code-only. Every report intended for the shared operating log or a human administrator must include:

- **Outcome:** what changed or what was learned.
- **Evidence:** the test, source, observation, or artifact that supports it.
- **Confidence:** verified, probable, uncertain, or unverified.
- **Limitations:** what the evidence does not prove.
- **Next step:** one actionable continuation.

Code, stack traces, JSON payloads, and raw diagnostic output may be attached as supporting artifacts, but they do not replace the readable summary. Never put secrets, access tokens, passwords, private keys, or unnecessary personal data into logs or memory notes.

## 8. Quality review checklist

Before delivery, check:
- Does the artifact answer the actual request?
- Is the audience clear and the tone appropriate?
- Are grammar, spelling, punctuation, and formatting consistent?
- Are names, numbers, dates, units, negation, and citations preserved?
- Are facts distinguishable from assumptions and recommendations?
- Are source-dependent claims cited?
- Are risks and limitations visible?
- Is any sensitive or unnecessary data included?
- Is the result complete and usable without reading source code?
- Are all claims about tests, deployment, approvals, and agent readiness supported by actual evidence?

## 9. Capability and release boundary

A workflow guide is a reusable instruction set. It does not itself supply general-purpose generation, translation, speech recognition, or text-to-speech. Those depend on an available runtime/model or browser capability and must be tested. If the model provider is unavailable, agents must report that limitation and may still produce deterministic templates, checklists, summaries of supplied material, and structured handoffs where the local implementation supports them. They must not fabricate fluency or claim that a draft was translated by a capable model when it was not.

The library package lifecycle remains draft → research → validation → pending approval → released. No agent rollout is permitted until the package is released and the Clone-only database boundary, authenticated delivery, and per-agent conformance checks are verified.
