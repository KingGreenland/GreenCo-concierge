# Clone execution-runtime reconciliation — 2026-12-09

## Decision

Do not merge or cherry-pick any of the older execution branches wholesale. Their histories are heavily diverged from the active Clone branch, and their runtime implementations do not satisfy the current no-spend / closed-gates requirement. Preserve them as research references only.

## Branch comparison

Compared the active branch `fix/librarian-retrieval-observability-and-gap-gating` against:
- `feature/isolated-code-execution` — diverged; 192 commits ahead and 2,641 behind.
- `feature/isolated-code-sandbox-and-jobs` — diverged; 170 ahead and 2,641 behind.
- `feature/isolated-code-sandbox-and-jobs-v2` — diverged; 202 ahead and 2,641 behind.
- `feature/runtime-artifact-and-operations-readiness` — diverged; 60 ahead and 2,545 behind.
- `feature/program-studio-generation-hardening` — diverged; 12 ahead and 2,498 behind.
- `feature/governed-self-evolution-scaffold` — diverged; 3 ahead and 3,068 behind.

These comparisons show meaningful prior work, but also substantial unrelated history drift. No branch was merged, cherry-picked, or modified.

## What the prior work contains

### Sandbox and jobs v2
The branch contains a fixed-command Python/Node validation runner, bounded file manifests, output limits, timeouts, deny-all egress, a separate polling worker, and PostgreSQL queue/lease handling. Its tests mock the Render SDK; they do not create or execute a real sandbox.

It is still a Render Sandboxes design. It requires a Render workspace, sandbox group, imported image, explicit compute plan, API key, worker activation, provider approval, and spend approval. It therefore cannot be activated under the current instruction to keep Render gates closed and incur no spend.

The supplied Dockerfile does not itself establish a Clone-owned host isolation boundary or document non-root execution, dropped Linux capabilities, a read-only root filesystem, seccomp/AppArmor enforcement, or resource-control verification. The Render microVM is the actual isolation boundary in that design; the Docker image alone is not proof of a secure sandbox.

### Governed self-evolution scaffold
The branch contains useful proposal validation: evidence lists, risk classification, separate approver, test gating, rollback plan, and restrictions on sensitive changes. Its own documentation explicitly says persistence, immutable audit events, execution, CI orchestration, staging, canary monitoring, and rollback automation are not implemented. It creates reviewable proposals only; it does not change source code or execute generated programs.

## Required architecture decision

Keep two capabilities separate:

1. **Untrusted program execution:** Clone-owned, offline, no secrets, deny-all network, bounded CPU/memory/process count/disk/time/output, cancellation, cleanup, immutable artifact hashes, and independently verifiable isolation. A normal subprocess or `python -I` is not a security boundary. Do not run arbitrary generated code until the host demonstrably provides a hardened namespace/seccomp/AppArmor or microVM boundary.
2. **Reference research:** a separately authorized acquisition/staging workflow. Verify source provenance, version/date, license/rights, integrity hash, and review status before a reference enters the Matrix or test fixtures. Generated programs must not receive direct network access.

## Immediate blocker and no-go conditions

The repository evidence available in this review does not establish that the current Clone runtime host exposes the kernel or virtualization controls needed to create and verify a hardened Clone-owned sandbox. No host capability probe was run, because no approved host execution interface is available in this task. No assumption is made that the Render web container supports KVM, namespaces, seccomp, cgroups, or privileged container operations.

Do not:
- open Render gates or add external network access;
- create Render Sandboxes, groups, images, workers, or paid resources;
- set spend/provider approval flags;
- run generated code in the web process or an ordinary subprocess;
- merge legacy branches into the active Clone branch;
- write to Matrix or any database while Clone database ownership/isolation remains unverified.

## Next safe implementation sequence

1. Establish a documented Clone-owned runtime host capability contract and obtain a read-only, owner-authorized capability report (kernel, namespaces, seccomp, cgroups v2, AppArmor/SELinux, virtualization availability, privilege model, filesystem mounts).
2. If the host cannot prove a suitable isolation boundary without privileged/gate changes, stop execution and request an owner-approved dedicated isolated runtime; do not weaken isolation to make tests run.
3. In parallel, build the campaign harness around deterministic synthetic inputs, expected-output oracles, immutable evidence records, test seeds, and per-case status. Harness tests must be distinguishable from generated-program execution.
4. Connect Creator → Orchestrator → Coder → independent Tester → evidence store; Evolver may propose changes only. Require separate human approval for every candidate promotion.
5. Run the 100-case campaign only after Gate 0 is genuinely satisfied. Count only actual execution plus independent oracle verification. Repair and rerun regressions until all required cases pass.

## Verification status

- Legacy branch/source review: completed for the files listed above.
- Branch merge/cherry-pick: none.
- Generated program execution in this review: none.
- Real sandbox created: none.
- External network or database access: none.
- Spend/deployment/Master changes: none.
- 100-case qualification: 0/100 executed; Gate 0 remains blocked.
