# GreenCo Clone Development Instructions — Owner-readable operating guide

**Version:** 1.0  
**Audit date:** 2026-12-10  
**Target:** isolated Clone Concierge only  
**Canonical branch:** `fix/librarian-retrieval-observability-and-gap-gating`  
**Clone service:** `srv-dc9j8jou01pc73a9sa10`  
**Controlling register:** `CLONE_TASK_EXECUTION_REGISTER.md`  
**Release gate:** GitHub issue #184  
**Status:** Published to the Clone development branch; not a runtime feature and not a Render deployment.

## 1. Mission and boundaries

Build the GreenCo Clone into a reliable, readable, secure, model-backed Concierge with a Librarian/Matrix knowledge system, specialist agents, program creation and a founder-controlled owner interface.

- Work only on the isolated Clone branch and Clone-owned artifacts.
- The public/base Master Concierge remains suspended, untouched, and excluded from task intake, agent routing, database access, tests, deployment, and fallback.
- Do not merge or deploy to `main`, Master, production, or a different Concierge.
- The user's prior no-Render instruction remains in force: do not use Render for development, testing, execution, diagnostics, deployment, or infrastructure changes. Use repository inspection and approved non-Render verification only.
- Do not query, read, write, migrate, seed, or reconfigure managed databases/Matrix until Clone ownership, exact database identity, backup/restore, and least-privilege role grants are independently proven through an approved private path.
- No paid model/API, paid hosting, plan upgrade, external provider, purchase, vendor commitment, or spending without explicit approval.
- No public-facing test, customer data intake, external acquisition, email send, payment, payout, live trading, physical device/plant control, or production release without its own approval and acceptance gate.

## 2. How work is assigned and completed

The task register is the single execution queue. Read it before starting. Reuse an existing task ID; create a new ID only when the requirement is genuinely new. Do not create parallel master lists.

For every task, record:
1. Objective and owner intent.
2. In-scope files/services and explicit exclusions.
3. Dependencies, risks, and required owner approvals.
4. Existing implementation to reuse; do not duplicate working code.
5. Acceptance tests and negative/security tests.
6. Exact source commit and CI/workflow run IDs.
7. Runtime installation evidence, where required and authorized.
8. Evidence readback, known limitations, rollback point, and final status.

**Status vocabulary**
- **DESIGNED:** architecture or acceptance criteria documented.
- **SOURCE IMPLEMENTED:** code exists; this does not mean it works.
- **CI VERIFIED:** exact commit passed the named automated checks.
- **INSTALLED:** the intended isolated runtime is running that exact commit.
- **LIVE VERIFIED:** the real intended workflow passed in the intended environment.
- **COMPLETE:** all required implementation, exact-head tests, installation, independent verification, evidence readback, security/rights review, and rollback criteria passed.
- **PARTIAL / BLOCKED / FAILED:** retain the exact missing evidence and next action. Never turn skipped tests into passes.

Do not claim background progress. Work is only performed when a tool or recorded artifact proves it.

## 3. Ordered development sequence

### Gate A — Preserve the Clone boundary
- Confirm canonical branch, commit, repository status, and allowed files before edits.
- Keep Master/main and unrelated feature branches out of the active build.
- Treat any cross-scope identity, database, queue, file, or agent reference as a deny condition until explained and tested.
- Preserve existing branches and failed attempts for audit; do not force-push or delete history.

### Gate B — Make the knowledge foundation dependable
- Complete the English reading/writing foundation and language catalog in source.
- Verify the approved Matrix database identity and separate read-only reader / narrowly scoped writer before any Matrix access.
- Install approved volumes with provenance, rights status, version/hash, retrieval citations, per-agent permissions, acknowledgements, and rollback.
- Librarian controls admission, comparison/deduplication, taxonomy proposals, activation, retirement, and indexing. Physical deletion is not an ordinary maintenance action.
- No silent filesystem/GitHub fallback when Matrix retrieval fails. Report the exact retrieval failure.

### Gate C — Establish real agent operations
- Reconcile the canonical 13 tester profiles with the actual runtime roster. A tester profile is not a running autonomous AI.
- Give each real agent a stable identity, declared capabilities, least-privilege scope, heartbeat, operating log, work adapter, and independent acceptance.
- Activate coordinator, Evolver, Librarian, and research workers only after database, queue, identity, and exact-head CI gates pass.
- Prove intake, assignment, helper handoff, lease/heartbeat, retry/dead-letter, completion evidence, and restart recovery using harmless Clone-only work.

### Gate D — Build two founder entry paths

The owner experience has two distinct entry paths. They share an authority policy, not a shared credential.

**Path 1 — Direct Clone Concierge login**
- A founder signs into the Clone directly and talks to the core program.
- The session is a human founder session, authenticated server-side and authorized on every request.
- It exposes only the founder's approved Clone controls, work, reports, and agents.
- Current source includes owner-authentication and owner-console foundations, but the deployed runtime audit reported OAuth/session authentication unconfigured. Do not tell the owner to sign in until a real end-to-end sign-in and denial test passes.

**Path 2 — God Concierge owner program**
- Build a separate personal AI companion for phone and laptop. It is registered in the Clone as its own AI/service identity and communicates directly with the Clone through authenticated, encrypted, narrowly scoped messages.
- The God Concierge is not a second human account, not a copy of the Clone, and must never impersonate the founder.
- The founder authenticates to the God Concierge UI; the God Concierge authenticates to the Clone with its own service identity and device-bound credentials.
- The God Concierge may relay approved instructions, retrieve status, summarize work, and request actions. High-impact commands require fresh founder confirmation/step-up authentication.
- The Clone authenticates the sender, checks its permission scope, validates command schema and replay protection, records the request and result, and rejects expired, revoked, duplicate, or unauthorized commands.
- Build a responsive installable PWA for iPhone and laptop first; a signed native iOS/Android/desktop package is a later release. Existing `owner-app.html` and `owner-app.webmanifest` are UI foundations only, not proof of a working app or authentication.
- Register each phone/laptop separately. Provide pairing, device key rotation, last-seen state, session timeout, active-session indicator, lost-device revocation, recovery, and audit history.
- Never expose generic shell access, arbitrary file-system control, broad API tokens, or unrestricted remote desktop merely because a device is enrolled.

**Authority model**
- Founder = verified human authority and final approver.
- God Concierge = owner-controlled personal AI peer with its own service identity and limited delegated scopes.
- Clone Concierge = core coordinator that authenticates, authorizes, records, delegates, and verifies work.
- Specialist agents = individually identified, least-privilege workers.
- Intelligence may challenge assumptions and recommend corrections. No AI may self-grant authority, impersonate the founder, approve its own protected action, or bypass the approval ledger.

### Gate E — Model and reasoning capability
- First evaluate local/self-hosted open-weight models with licenses suitable for GreenCo; no paid provider is enabled by default.
- A visiting AI may be benchmarked on observable tasks. Record model/version/license, task, prompt, output, quality, failure, latency and cost where applicable.
- Reuse lawful, observable techniques by rewriting them as GreenCo procedures, evaluators, prompts, orchestration logic, or permitted training examples. Do not extract proprietary weights, hidden reasoning, confidential internals, or restricted datasets.
- Keep model weights, GreenCo knowledge, customer-owned data, and task retrieval separate. User data is not training data without explicit informed consent.
- Activation requires quality, safety, privacy, licensing, resource, and owner-approval gates.

### Gate F — Program creation and safe evolution
- Planning, code drafting, source execution, testing, repair, and deployment are separate capabilities.
- Keep execution disabled until a Clone-owned sandbox proves no-egress/no-secrets isolation, resource limits, cancellation, cleanup, immutable artifacts, and independent test oracles.
- The 100-case generated-program qualification counter starts at 0/100 actual execution cases. Unit tests and synthetic simulations do not count as program-execution cases.
- Evolver may propose changes; it cannot self-approve, self-deploy, or alter protected authority/security controls.

### Gate G — Whole-product acceptance
- Reconcile every product in the master index: member identity/workspaces, social/discovery, Creator/Program Studio, CAD, games, video, email, health/emergency, device control, payments, finance, vendors, manufacturing, federation, and standalone Concierge.
- Keep staged products labeled as staged. Each needs its own integration, rights, security, safety, financial, and end-to-end acceptance.
- Payment, financial execution, physical systems, health-critical use, and production publishing remain disabled until their separate approvals and professional reviews pass.

## 4. Current known baseline and blockers

Last inspected Clone deployment: commit `f8cf0818e5e1b204eaf2891e73844a537a69e22d`, deployment `dep-dcdcmot9el5s73edv6b0`. The service is configured to the Clone branch with auto-deploy off. The current branch subsequently advanced to `418e5cf3ae15f54320b0c47771693f6fce508d64`; its exact-head checks showed test, disposable PostgreSQL, and component-autoconnect success; external smoke and KJV acceptance were skipped. This is not full live acceptance.

Confirmed open blockers:
- Clone/Master database separation and least-privilege Matrix roles are not proven.
- Live Matrix retrieval/indexing and per-agent delivery/acknowledgement are not proven.
- Durable agent registry, live workers, coordinator dispatch, and operating-log persistence are gated.
- Owner OAuth/session is not configured; the owner PWA is a source scaffold, not an authenticated operational app.
- God Concierge identity, model runtime, device enrollment, secure relay, and remote command approvals are not implemented end-to-end.
- Generated-program execution qualification is 0/100.
- Archive encryption/key management, customer ownership enforcement, and backup/restore drill remain open.
- Broad ingress and outbound egress policy need an approved security design; do not guess an allowlist.
- Speech and translation references/profiles are not a verified speech or translation service.

## 5. Reporting format

Every owner update must include:
- exact branch and source SHA;
- installed deployment SHA, if any, separately;
- milestones complete / total, with each milestone's acceptance definition;
- completed items with evidence;
- partial/blocked/failed items with blocker and next action;
- tests passed, failed, and skipped separately;
- changes made and not made;
- rollback reference;
- next single highest-priority task.

**Never use a percentage based on lines of code, files, number of agents, or features merely listed.** Use the milestone counter in the task register, and label it as a milestone-closure ratio—not a claim that the whole GreenCo product is that percentage complete.
