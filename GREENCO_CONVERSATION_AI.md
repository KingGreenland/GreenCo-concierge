# GreenCo Conversation AI — owned baseline

## What this is
A dependency-free Python conversation prototype owned in this repository. The first baseline uses a multinomial Naive Bayes intent classifier trained from a small, human-authored seed corpus, bounded recent-turn context, explicit response policies, and delegation to GreenCo's existing permission-aware navigation layer.

## What it is not
It is not a transformer/LLM, it does not have broad world knowledge, it does not generate arbitrary fluent prose, and it does not execute tools, code, payments, or deployments. Low-confidence inputs are routed to clarification/navigation rather than fabricated answers.

## Training design
- The starter examples live in `greenco_conversation_ai.py`; an additional checked-in corpus lives at `data/greenco_conversation_seed_v1.json` and is loaded at startup.
- `greenco_training_engine.py` validates additional examples.
- Training requires explicit maintainer approval, review, and a non-sensitive flag.
- Private conversations, passwords, credentials, financial/customer data, health details, and unreviewed material must never be harvested as training data.
- The expanded corpus is project-authored from general language and software-engineering knowledge. It is not a dump of another model's private training database or weights.\n- This initial trainer swaps an in-memory model only; it does not persist a learned model or change production weights. The checked-in seed corpus is reloaded at each process start.
- `tests/test_greenco_conversation_ai.py` exercises behavior and safety gates.

## Next research and engineering stages
1. Establish held-out evaluation data and measure per-intent precision/recall, confusion matrix, and calibration.
2. Expand project-owned examples with reviewed paraphrases and hard negatives.
3. Add durable versioned training datasets and reproducible model artifacts with rollback.
4. Add a retrieval layer over GreenCo-authored documentation with source attribution.
5. Research an owned small transformer architecture and training corpus strategy. Pretraining a capable general language model from random initialization requires very large datasets and compute; a practical staged route is to own the orchestration, tokenizer, datasets, evaluation, fine-tuning pipeline, and deployable model artifacts while using only explicitly approved public/licensed data.
6. Add tool communication through typed schemas, capability allowlists, authorization checks, audit records, and explicit confirmation for consequential actions.

## Cost and deployment
Standard-library only; no external AI provider, model API, GPU requirement, or paid inference call. This is suitable for testing as a lightweight intent/conversation layer, not for claiming LLM-level intelligence.
