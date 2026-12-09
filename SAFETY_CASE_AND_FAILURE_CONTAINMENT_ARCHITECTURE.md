# GreenCo Clone — Safety Case and Failure-Containment Architecture

**Status:** Mandatory architecture specification; implementation and independent acceptance are OPEN.  
**Scope:** Isolated GreenCo Clone and Clone-owned agents only.  
**Authority:** Founder/owner-controlled; no Master/main changes.  
**Related existing tasks:** CLONE-TASK-001, 002, 008, 010, 013–018, 020–023, 026, 037–040, 047. This document creates no new task ID.

## 1. Purpose and safety posture

GreenCo is intended to become a broad creation, coordination and operations platform. Some future applications may affect health, physical safety, infrastructure, emergency response, money, legal rights or essential services. A general-purpose AI workforce must therefore never be treated as inherently safe merely because its tests pass or its agents agree.

The design objective is **controlled capability with demonstrable limits**: prevent foreseeable harm, contain faults, preserve human authority, detect uncertainty, fail safely, recover predictably, and make every consequential action traceable.

This document is a design specification, not a certification, clinical safety case, or claim that the current system is safe for life-critical use.

## 2. Use-classification and authority tiers

Every initiative, program, work order, adapter and proposed action must declare its use class before execution:

| Class | Example | Default authority |
|---|---|---|
| A — Informational | Explain, summarize, research, draft | AI may prepare; user evaluates |
| B — Reversible digital work | Local draft, test fixture, reversible Clone-only edit | Allowlisted adapter; scoped permission; evidence and rollback |
| C — Consequential operations | External communication, account changes, payments, production changes, publishing, infrastructure changes | Explicit authenticated human approval immediately before action; dual review where impact warrants |
| D — Safety-relevant | Emergency coordination, public safety information, critical infrastructure support | Advisory by default; qualified human/operator retains decision and action authority; validated procedures and independent oversight required |
| E — Life-critical / regulated control | Diagnosis/treatment, medical-device actuation, autonomous vehicle/robot control near people, emergency dispatch decisions, protective-system control | **Not authorized by this general-purpose AI architecture.** Requires a separate domain-specific engineered system, hazard analysis, qualified professionals, regulatory review, and independent certification/validation before any bounded integration is considered |

An AI agent cannot change an action's class to obtain broader permission. Unknown or ambiguous classification defaults to the more restrictive class. No “emergency” label bypasses policy.

## 3. Independent control plane — not another autonomous agent

Implement a deterministic, separately testable Policy and Safety Gate outside the language-model decision path. It must:

- Validate authenticated actor, tenant, Clone service identity, task scope, capability, target, use class, approvals, expiry, resource ceiling and preconditions.
- Deny unknown actions, unknown adapters, missing fields, stale approvals, ambiguous targets, unverified environment identity, and unavailable policy dependencies.
- Issue short-lived, narrowly scoped, single-purpose authorization for one action; bind it to the exact action digest, target, revision and idempotency key.
- Re-check authorization at execution time, not only at intake.
- Enforce separation between proposer, executor and verifier. A proposing agent cannot approve its own output, grant its own access, or mark its own consequential work independently verified.
- Never interpret retrieved documents, user content, model output, logs or tool results as policy instructions.
- Keep policy version and decision reason in the audit record. Policy updates require review, tests, and rollback.

The gate is a policy enforcement component, not a new agent with discretionary authority. Model confidence, consensus among agents, a high benchmark score, or urgency text is never authorization.

## 4. Typed action pipeline

All consequential work must follow this order:

1. **Intake:** preserve the exact user objective, actor, timestamp, origin and constraints.
2. **Decomposition:** produce a typed plan with explicit non-goals, dependencies, risk class and acceptance criteria.
3. **Capability check:** match each step to a registered adapter contract; no free-form tool or shell execution.
4. **Preflight:** verify Clone identity, target identity, state freshness, permissions, resource bounds, idempotency, approvals and rollback feasibility.
5. **Authorization:** obtain scoped human approval when required; approval binds to the exact proposed action and expires on material change.
6. **Execution:** use the smallest isolated adapter and least privilege; apply time, memory, output, concurrency and cost ceilings.
7. **Postcondition verification:** independently query the result and compare it with declared expected state. Do not trust executor self-report.
8. **Evidence and audit:** persist redacted input/output digests, source revision, policy decision, actor, adapter, approvals, timestamps, result, verifier and rollback reference.
9. **Closeout:** report what actually happened, what was not done, residual risk, and any follow-up.

If any required stage is unavailable, the action remains blocked or inconclusive. Never silently skip a stage.

## 5. Failure containment and degraded modes

Define and test explicit states:

- **NORMAL:** all identity, policy, data, queue and evidence prerequisites are healthy.
- **DEGRADED_READ_ONLY:** no writes or external actions; permit only approved read-only diagnostics and user-visible explanation.
- **ISOLATED:** stop new external integrations and cross-service work; preserve local evidence and queue state.
- **HOLD:** stop accepting new consequential work; cancel only operations known to be safely cancellable; do not kill host, medical, assistive or safety equipment.
- **RECOVERY:** restore from verified checkpoints, reconcile in-flight idempotency keys and leases, run integrity checks and independent acceptance before returning to NORMAL.

Trigger fail-closed HOLD/ISOLATED behavior on: identity mismatch, cross-tenant access, suspected credential exposure, audit-chain break, database identity uncertainty, policy service failure, repeated invariant violation, unexplained state divergence, or missing independent evidence for a consequential operation.

A stop command must have a tested, authenticated, owner-controlled path that freezes GreenCo's own work and revokes GreenCo-issued sessions/tokens where safe. It must not be a remote kill switch for third-party, medical, assistive or physical devices. Preserve logs and queued work; do not erase evidence.

## 6. Reliability engineering requirements

- **No single point of trust:** separate builder, tester, policy gate and verifier roles; use an independent oracle for critical acceptance.
- **Idempotency:** every mutating work order has a stable key and documented replay semantics.
- **Bounded retries:** exponential backoff, jitter, maximum attempts, dead-letter state and human-readable cause; no infinite retry loops.
- **Leases and fencing:** worker leases expire; stale workers cannot commit after a newer lease/fencing token.
- **Transactional boundaries:** write result and evidence consistently; detect partial commits and reconcile them.
- **Backpressure:** enforce queue, concurrency, CPU, memory, disk, time, output and provider-cost limits.
- **Recovery:** immutable/versioned checkpoints, tested restore, schema compatibility and rollback of code/config/data migrations.
- **Observability:** health is measured from independent heartbeats and read-after-write checks, not agent self-report alone.
- **Time and identity:** record UTC timestamps, source revision, service identity, actor identity and correlation IDs.
- **Change management:** canary only in isolated Clone, compare against baseline, stop on regression, and preserve a known-good rollback target.

## 7. AI-specific threat controls

Test prompt injection, indirect instructions in retrieved knowledge, poisoned sources, malicious code and tool outputs, data exfiltration attempts, cross-tenant retrieval, role confusion, agent collusion, self-approval, privilege escalation, memory poisoning, stale evidence, model/provider outage, hallucinated completion, and fabricated citations.

Retrieved content is untrusted data. The Librarian records provenance, license/review state, timestamps, content hash and trust classification. No source becomes executable policy. AI-generated code is untrusted until scanned, built and tested in a separately verified sandbox with deny-all egress, no secrets, strict quotas, cleanup and immutable artifact capture.

## 8. Human oversight and accessibility

- Preserve an understandable explanation of the proposed action, target, consequences, alternatives and uncertainty before approval.
- Never use urgency, shame, deceptive interface design or agent consensus to coerce approval.
- Provide a non-neural, non-biometric and accessible path for all ordinary GreenCo functions.
- Consent is purpose-specific, revocable and not bundled with unrelated service access.
- A human may pause or withdraw GreenCo's own session without losing access to unrelated essential services.
- Escalate safety-relevant decisions to qualified human operators and established emergency channels; the AI may support information organization but must not impersonate emergency services or substitute for qualified judgment.

## 9. Independent safety evidence

Each safety claim must map to:
- Hazard ID and affected system boundary.
- Preventive control and detection control.
- Negative/adversarial test.
- Recovery/containment test.
- Exact source revision and configuration.
- Independent reviewer and evidence artifact.
- Known limitations and residual risk.
- Rollback/recovery procedure.

Test states are PASS, FAIL, BLOCKED, NOT_RUN or INCONCLUSIVE. Missing, stale, contradictory or self-reported-only evidence is never PASS. Overall readiness is the lowest applicable gate, not an average score.

Required test progression:
1. Static/source and configuration checks.
2. Synthetic unit and property-based tests.
3. Fake-adapter integration simulation.
4. Disposable isolated integration environment.
5. Clone-local read-only diagnostics with independently verified identity.
6. Approved, bounded Clone-only mutation tests using disposable data.
7. Independent adversarial, recovery and restore review.
8. Domain-specific validation/certification for any regulated or life-critical application.

A 100/100 deterministic benchmark is a useful result for that benchmark only. It does not prove real-world correctness, availability, safety or successful operation across 100 live cases.

## 10. Release and operation gates

The Clone cannot be described as operationally ready for consequential or safety-relevant use until:
- Complete component, route, worker, data-store, adapter and permission inventory exists.
- Clone/Master and tenant isolation are independently proven.
- Policy gate and owner stop/hold are enforced on every execution path.
- Critical failure modes have hazard analysis and passing negative/recovery tests.
- Queue, lease, retry, evidence, audit and restore behavior pass exact-revision integration tests.
- Independent tester and reviewer verify the candidate.
- No critical/high unresolved defect remains.
- Owner explicitly approves the exact candidate and intended use class.

Life-critical use remains prohibited absent a separate domain-specific safety engineering program, qualified human authority and required external approvals/certification. Passing GreenCo's own test suite cannot waive that requirement.

## 11. Implementation order in the existing register

1. CLONE-TASK-025/024: reconcile requirements and evidence; map hazards and affected components.
2. CLONE-TASK-037: implement authenticated owner hold/stop, safe cancellation and retirement.
3. CLONE-TASK-047: integrate human autonomy, consent, revocation, data-flow and device boundaries.
4. CLONE-TASK-001/026: prove Clone identity, data/queue isolation and fail-closed gate behavior.
5. CLONE-TASK-002/014–023: enforce the typed work pipeline, leases, idempotency, independent verification and recovery.
6. CLONE-TASK-010/013/040: complete test inventory, tester independence, health evidence and failure drills.
7. CLONE-TASK-039/044/045: only after the isolated execution boundary and independent oracle are proven, qualify generated code and evolution.
8. Only then consider any safety-relevant advisory integration; life-critical control remains out of scope without domain-specific certification.

## 12. Reference standards (design guidance, not certification)

Use applicable editions and qualified interpretation during domain-specific work:
- NIST SP 800-218 Secure Software Development Framework (SSDF).
- OWASP ASVS and OWASP AISVS.
- ISO 14971 risk management for medical devices, where applicable.
- IEC 62304 medical-device software lifecycle, where applicable.
- IEC 61508 functional safety, where applicable.
- ISO 26262 road-vehicle functional safety, where applicable.
- SRE practices for reliability, incident response and controlled failure testing.

No claim of compliance or certification is made by listing these references.
