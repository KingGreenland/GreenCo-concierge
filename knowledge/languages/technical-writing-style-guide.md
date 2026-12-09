# GreenCo Technical and Professional Writing Style Guide

Status: Internal style reference, version 1.0.0.

## Standard document structure

For most work products use:
1. Title and purpose.
2. Scope and intended reader.
3. Summary or recommendation.
4. Facts, requirements, and assumptions.
5. Method or implementation.
6. Evidence, tests, and sources.
7. Risks, limitations, and unresolved issues.
8. Next steps, owner, and revision information.

## Plain-language rules

- Put the main point first.
- Use active voice where the actor matters.
- Prefer familiar words over jargon.
- Define acronyms on first use.
- Keep paragraphs focused on one idea.
- Use numbered steps for sequences and bullets for unordered items.
- Use tables for comparisons, not for ordinary prose.
- Distinguish mandatory requirements from suggestions.
- Avoid inflated claims such as “fully operational” without acceptance evidence.

## Status vocabulary

Use these states consistently:
- **Verified:** supported by current test or runtime evidence.
- **Implemented—not verified:** source exists but acceptance evidence is incomplete.
- **Blocked:** a named dependency prevents safe completion.
- **Deferred by control:** deliberately disabled pending a prerequisite or approval.
- **Not started:** no implementation evidence exists.

## Evidence and uncertainty

Label facts, estimates, assumptions, and recommendations. Cite sources close to the claims they support. State source dates and jurisdictions. When evidence conflicts, describe the conflict and do not hide it behind a single confident sentence.

## Change reports

A code change report must identify the affected component, behavior changed, tests run, test result, deployment state, and rollback reference. Source code should be attached or linked separately; the report itself must remain readable without opening the code.
