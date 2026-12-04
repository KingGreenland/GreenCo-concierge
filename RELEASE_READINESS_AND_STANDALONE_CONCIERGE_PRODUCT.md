# GreenCo Release Readiness and Standalone Concierge Product

> **Current controlling status:** Use [MASTER_PRODUCT_INDEX.md](MASTER_PRODUCT_INDEX.md) for the unified application, complete program catalogue, active candidate branch and current release gates. This document retains earlier audit evidence and historical branch checkpoints; older PR/branch references below are not the current release target. The active candidate is `integration/unified-product-acceptance` under draft PR #81; it is unmerged and undeployed.


Status date: 2026-12-03
Repository: KingGreenland/GreenCo-concierge

## Product decision

GreenCo will maintain two distinct products on a shared, governed intelligence foundation:

1. Website Concierge: operates authorized GreenCo website and member/business-development workflows.
2. Standalone Concierge: separately installable and sellable software for supported phones, computers, tablets, and authorized connected devices.

The products may share versioned intent, learning, safety, and orchestration libraries, but must have separate application shells, deployment packages, customer identity boundaries, permissions, and release controls. Website membership must never grant access to a customer's standalone installation or another customer's data.

## Existing program catalogue

The Program Studio prototype identifies three initial program families:
- Business Workflow Planner / GreenCo Business Assistant
- Research Question Builder / GreenCo Research Assistant
- Scientific Pattern Explorer / GreenCo Pattern Trainer

The repository also describes broader custom software, research, and end-to-end creation services. Those remain service designs or planning foundations until model-backed generation, isolated execution, persistent customer projects, review, and delivery are implemented.

## Shared concierge core

The shared core is intended to contain:
- Context-first conversational intent handling
- Consent-bound adaptive-learning policy
- Versioned command and tool contracts
- Governed evolution proposals and release gates
- Authorization and policy evaluation
- Auditable execution receipts and failure reporting
- Tenant isolation and customer-controlled personal memory

The shared core must not become a shared customer-memory pool. Personal memories remain tenant-specific. Shared improvement, where separately opted into, is restricted to minimized non-content operational signals. Private messages, raw recordings, overheard speech, sensitive traits, credentials, and precise location are excluded.

## Standalone product packaging targets

- iOS/iPadOS client
- Android client
- Windows/macOS desktop client
- Browser access as an optional conduit
- Official, user-authorized device integrations through a capability registry and supported adapters

The first deliverable should be a platform-neutral core API and one reference client. Additional native clients follow after authentication, secure storage, permissions, accessibility, update signing, and cross-platform tests are established.

## Command execution requirements

A clear ordinary command should execute without redundant confirmation when the user is authenticated, authorized, the target capability is available, and the action is within policy. The system must verify the service/device receipt and report the exact result. A request proposal or accepted API response is not proof of execution.

High-impact, unsafe, financial, security-sensitive, or irreversible operations retain their required approval gates. Remote stove ignition and security bypass/disarm remain prohibited. Certified life-safety systems cannot be replaced by this product.

## Release inventory and current boundaries

- Website: deployed prototype exists; do not assume unmerged pull-request code is live.
- Program Studio: browser prototype and server-side planning endpoint exist; no model-backed code generation or code execution.
- Website concierge: conversational navigation foundation exists; not a full autonomous agent.
- Human connection: consent-first conversational flow exists in an unmerged pull request; no real member directory, matching, or introductions.
- Signal Finder: bounded device-intent proposal and command-contract code exists in an unmerged pull request; no device discovery, adapters, monitoring, notifications, or actuation.
- Adaptive learning: consent and intent primitives are integrated in the development branch. A separate member-account path stores declared preferences and applies enabled settings to deterministic navigation replies; the platform-wide learning module itself has no persistent learning store, live recommendations, voice/speaker detection, or model training.
- Governed self-evolution: proposal and approval scaffold exists in an unmerged pull request; no autonomous code execution or deployment.
- Payments and 5% marketplace commission: policy/design code exists; no live checkout, payment splitting, vendor payout, or collection.
- Tier 1 social network: interface prototype only; accounts, durable social graph, publishing, feed, messaging, moderation, and matching remain incomplete.
- Tier 2 business workspace: remains fail-closed pending dedicated privileged authentication, MFA, authorization, and audit controls.
- Video: no video asset or video-production deliverable was located in the repository inventory at this review. No video is represented as complete.

## Release sequence

1. Review and validate the existing stacked pull requests in dependency order; do not merge a child branch before its prerequisite.
2. Run the full regression suite and CodeQL on the exact final candidate commit. Resolve failures and review warnings.
3. Integrate and test the shared concierge core without weakening Tier 1/Tier 2 or tenant boundaries.
4. Harden the basic member identity/profile foundation with verified email ownership, password recovery, MFA, export/correction/deletion workflows, audit, retention, and independent security/privacy review.
5. Implement one real model-provider integration only after explicit owner approval of provider, cost, and usage limits; keep credentials server-side.
6. Implement isolated code execution, dependency and secret scanning, adversarial testing, and human release review.
7. Implement device adapters one capability at a time, beginning with low-risk read-only/status and notification paths; verify receipts end-to-end.
8. Complete payment-provider eligibility, legal/tax review, signed agreements, ledger, webhook reconciliation, and payout tests before enabling any collection.
9. Build and sign standalone client packages; test supported operating systems, upgrades, revocation, offline behavior, accessibility, and uninstall/data deletion.
10. Deploy only after owner approval, with a verified rollback and exact deployed commit recorded.

## Owner approvals still required

- No spending, subscriptions, paid APIs/models, or external commitments without explicit approval.
- No merge or deployment is authorized by this document.
- No payment collection, transfers, or payouts until separately approved and all legal/provider/security gates pass.
- No public release of protected customer work or invention material without the appropriate approval and IP clearance evidence.

## Definition of execution-ready

A feature is execution-ready only when its implementation exists, tests pass on the exact candidate commit, security/privacy review is recorded, required permissions and integrations are verified, failure handling and rollback are tested, documentation matches actual behavior, and the owner has approved any gated release action. A roadmap, mockup, proposal, or API intent response alone does not meet this definition.
