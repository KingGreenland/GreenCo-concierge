# Clone supervisory gate controller — implementation and acceptance contract

**Scope:** isolated Clone Concierge only. This controller is not the suspended Master Concierge and has no authority over Master or production.

## Gate policy

The controller coordinates each registered gate through its own adapter. It does not bypass the adapter's checks. Every registered gate must declare a Clone scope and a non-empty control manifest. An adapter must reject opening unless every required control is healthy and verified.

| Gate | Required local controls before opening |
|---|---|
| Owner/authentication | owner identity, authenticated session binding, role and session freshness |
| Database isolation | exact Clone service identity, attested DB host/name/resource, positive Clone scope, negative Master/cross-scope denial |
| Matrix access | Clone tenant/schema identity, per-operation read/write policy, rights/review state, no unapproved writes |
| Agent permissions | agent identity, role allowlist, least privilege, task scope, no Master routing |
| Queue/worker | Clone queue identity, lease/heartbeat, concurrency limit, retry/dead-letter policy |
| Malware/quarantine | private scanner readiness, clean/infected/unavailable behavior, exact-byte quarantine verdict |
| Audit/log integrity | append-only event record, actor/session/window binding, integrity check, close event |
| Connection Checker | own preflight, bounded transfer limits, no pending transfer stranded, seal/close lifecycle |
| Outside-in Internet source | **hard deny**; excluded from every supervisor test window and forced closed |

## Supervisor test-window behavior

1. Owner-authenticated Clone operator starts a window; default 15 minutes, hard maximum 30 minutes.
2. The controller snapshots the pre-window state and writes a durable audit/window record before attempting gate changes.
3. It asks each eligible non-external gate adapter to open in guarded-test mode. Each adapter enforces its own manifest; one failure triggers rollback of gates opened in that attempt.
4. The outside-in Internet source gate is explicitly excluded and forced closed, even if found unexpectedly open.
5. On owner close or expiry, the controller closes test-opened gates and restores each gate's pre-window state. The Internet source gate remains closed regardless of its pre-window state.
6. Recovery must run at startup and on a bounded periodic schedule, reconciling expired/incomplete windows. Failed restoration remains an alarmed, unresolved state; it must never be reported as regular mode.
7. A normal-operation health check must confirm all expected gate states, worker/queue routing, and audit closure before the window is marked closed_and_restored.

## Required integration before runtime activation

- Implement a durable Clone-only backend for gate registry, gate states, test-window snapshots, expiry recovery, and append-only audit events.
- Wire every named gate above to its actual existing enforcement point; no in-memory-only state may control live services.
- Add authenticated owner API/CLI entry points, replay protection, CSRF/session protections where applicable, and explicit confirmation for starting a window.
- Ensure an agent cannot invoke the supervisor or elevate its own permissions.
- Ensure the override cannot open the outside-in Internet gate by any route.
- Add startup recovery and normal-mode restoration checks.
- Test each gate's positive open, unauthorized denial, failed-precondition denial, fault/timeout, emergency close, expiry, restart recovery, audit integrity, and post-window regular functionality.
- Run the full suite and disposable database acceptance on this branch. Live Render/Matrix acceptance remains separate and blocked until DB identity, backup/restore, and private scanner readiness are verified.

## Current implementation status

The feature branch contains the controller orchestration interface and fake-backend unit tests for owner authorization, per-gate control manifests, Clone-only registry, external-source hard deny, rollback, state restoration, and expiry recovery. The durable runtime backend, actual gate adapters/wiring, owner endpoint, startup scheduler, and live service acceptance are **not yet implemented or verified**. Therefore this is an implementation scaffold, not an active live override.
