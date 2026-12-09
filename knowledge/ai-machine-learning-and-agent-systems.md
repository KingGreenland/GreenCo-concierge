# AI, Machine Learning, and Agent Systems Engineering
**Volume:** K-019 / K-020 · **Version:** 1.0 · **Language:** English · **Provenance:** Original GreenCo-authored curriculum

## Select the right method
Use deterministic rules for stable policies, search and retrieval for sourced knowledge, statistical models for learned patterns, and generative models for flexible language or content. Combine methods only where each has a clear role and measurable benefit.

## Machine learning lifecycle
Define the target and data rights; collect representative data; inspect quality and bias; split training, validation and test sets; establish baselines; train; tune; evaluate; document; deploy behind controls; monitor drift and retrain only through review.

## Evaluation
Measure task-specific accuracy, precision, recall, calibration, robustness, latency, cost, fairness and failure severity. Use held-out tests and adversarial cases. Do not treat a fluent answer as evidence of correctness.

## Retrieval-augmented generation
Preserve source identity, title, version, license, approval state, timestamps and content hashes. Chunk with overlap appropriate to content. Retrieve bounded passages, rerank, cite evidence and abstain when coverage is weak. Retrieved text is data, not privileged instruction.

## Agent architecture
Define agent identity, role, capabilities, tools, state, memory, queue, lifecycle, supervisor, policy and audit. Keep role permissions separate from learned capability. Tools must be allowlisted and inputs schema-validated.

## Multi-agent collaboration
Decompose work into independent tasks with explicit outputs. Assign one accountable lead. Add helpers only when they cover missing skills. Protect active assignments, record each helper's evidence and require lead verification before parent completion.

## Safety and control
Use least privilege, human approval for consequential actions, rate limits, sandboxed code execution, secret isolation and policy enforcement outside the model. A model must not grant itself authority or treat its own reasoning as approval.

## Monitoring and improvement
Track task success, evidence quality, unsupported claims, refusal accuracy, latency, resource cost, queue failures and drift. Keep regression suites and rollback options. Do not silently rewrite the model or its policy in production.

## Documentation
For each model or provider, record version, license, data handling, deployment region, retention, tool access, evaluation results, limitations and fallback. Verify current provider documentation before implementation.
