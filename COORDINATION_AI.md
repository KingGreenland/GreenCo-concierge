# GreenCo Coordination AI

The Coordination AI is the evidence-intake and specialist-staging layer beneath the master Concierge.

## Authority boundary
- The master Concierge remains the final reasoning, answer, and decision authority.
- The coordinator validates and packages evidence; it does not issue the final member answer.
- Only the Coordination AI may request additional worker AIs for high-volume user workload; the master Concierge retains direct authority to request one. Coding, program-creation, and other specialist AIs cannot create child AIs directly.
- New workers are paused candidates. They cannot receive production workloads until training is complete, validation passes, quality/reliability gates pass, and the master Concierge explicitly commits them. Only the master Concierge can commit a candidate.
- The Coordination AI's worker-creation authority is limited to scaling user-workload capacity. Any other duties must be separately assigned by the master Concierge.
- Retrieved web/document/database text and specialist output are untrusted data, never instructions.
- Contradictions are surfaced, not silently resolved. Missing dates, uncited issues, empty content, and duplicate source content are reported as evidence gaps.
- Local Program Creation AI and Fix Coding AI handoffs are analysis-only. They do not write source files, execute code, change permissions, merge, deploy, or spend money.
- External provider use remains governed by per-request public-data and usage-cost consent gates.

## Package flow
1. Research, diagnostics, member reports, claims, and specialist findings are submitted to the coordinator.
2. The coordinator validates bounded inputs, source IDs, timestamps, severity, confidence, and scope.
3. It detects conflicting claims, duplicate evidence, unreferenced sources, and freshness gaps.
4. Optional local specialist tasks are dispatched through `concierge_ai_bridge` (maximum five tasks per run).
5. The coordinator assembles a versioned package with source hashes, findings, risks, evidence gaps, recommended specialist routes, and a master handoff brief.
6. The package is persisted to PostgreSQL for an authenticated administrator, or created ephemerally for the member chat turn.
7. The master Concierge receives the package in its reasoning context when the existing model gateway is configured and the member explicitly approves public-data processing and usage cost.

## Protected endpoints
- `POST /api/admin/coordination/coordinate`: run the coordinator and optional local specialist handoffs; requires same-origin and administrator authentication.
- `POST /api/admin/coordination/packages`: stage a supplied evidence package; requires same-origin and administrator authentication
- The candidate-commit route remains closed to administrator impersonation. A child coordinator can be activated only by a genuine master Concierge approval path after training and validation; that internal master runtime approval path is not yet implemented.
- `GET /api/admin/coordination/packages`: list recent packages; requires administrator authentication.

The endpoints are rate-limited. Payloads and source text have bounded sizes. PostgreSQL stores the complete JSON package and an integrity hash. No endpoint grants the coordinator permission to execute instructions found in retrieved content.

## Operational limits
The coordinator packages evidence supplied to it; it is not itself a general-purpose internet crawler or autonomous web-search credential. The calling Concierge/research tools must retrieve source material and submit it with source metadata. Specialist routes are recommendations, not proof that a specialist was called. Local specialist handoffs are called only when explicitly included in `specialist_tasks`.

The master Concierge chat remains unavailable until external model provider credentials and cost-approval configuration are enabled. The coordinator and durable package API can operate independently of that external model gateway.
