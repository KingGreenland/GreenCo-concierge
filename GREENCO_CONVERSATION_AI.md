# GreenCo Conversation AI — owned baseline

## What this is
A dependency-free Python conversation system owned in this repository. It combines a multinomial Naive Bayes intent classifier, bounded recent-turn context, explicit response policies, the permission-aware navigation layer, and `greenco_reasoning_core.py` for unfamiliar requests.

## What it is not
It is not a transformer/LLM and does not have broad learned world knowledge or open-ended fluent generation. The reasoning core is deterministic symbolic planning: it extracts explicit constraints, flags selected unknowns and risks, drafts a general problem-solving sequence, and lists verification checks. It does not independently prove facts or execute tools, code, payments, or deployments.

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
6. Expand the symbolic reasoner with domain-specific knowledge retrieval, evidence citations, testable domain solvers, and held-out evaluations.\n7. Add tool communication through typed schemas, capability allowlists, authorization checks, audit records, and explicit confirmation for consequential actions.

## Cost and deployment
Standard-library only; no external AI provider, model API, GPU requirement, or paid inference call. This is suitable for testing as a lightweight, owned intent + symbolic reasoning layer, not for claiming LLM-level intelligence. The reasoning core is installed in the development concierge path only.
