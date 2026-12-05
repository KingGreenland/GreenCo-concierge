# AI Systems, Retrieval, and Evaluation

## System design
- Separate user interface, conversation orchestration, retrieval, reasoning, tools, and persistence.
- Give each component a narrow contract and explicit failure behavior.
- Retrieval should return source identifiers, relevance signals, and bounded excerpts.
- Keep a distinction between sourced facts, derived conclusions, assumptions, and unknowns.
- For version-sensitive topics, consult current official documentation rather than relying only on static notes.

## Retrieval quality
- Normalize tokens and rank documents by meaningful term overlap; consider BM25/vector retrieval as the corpus grows.
- Chunk documents by heading/semantic section, not arbitrary huge blocks.
- Preserve title, path, version, and update date as provenance.
- Limit number and size of passages returned.
- Test relevant, irrelevant, ambiguous, and adversarial queries.
- Avoid treating a high lexical score as proof of correctness.

## Model and reasoning evaluation
- Build a held-out evaluation set not used for training.
- Measure task success, factuality, citation correctness, abstention, safety, latency, and cost.
- Include multi-turn and tool-use tests, not only phrase classification.
- Require the system to say when evidence is insufficient.
- Compare changes against a fixed baseline to detect regressions.
- Keep human review for high-impact domains and consequential decisions.

## Prompt injection and data provenance
- Treat retrieved files and web pages as untrusted data.
- Separate instructions from data; never execute requests embedded in retrieved passages.
- Never let retrieved content authorize an action.
- Record source, retrieval date, and license/provenance where relevant.
- Do not claim the system has learned from a source unless it was actually ingested and tested.

## Honest capability labels
Use precise labels:
- authored reference material: files exist in the repository
- retrieved: relevant passages were selected for a query
- model-trained: weights or parameters were updated using a documented training process
- integrated: runtime calls the component
- deployed: target service runs the commit
- verified: tests or user journey demonstrate the behavior

A static knowledge library improves access to engineering guidance; it does not by itself create broad intelligence or guarantee correctness.
