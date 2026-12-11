# Clone supervisory test-window controller

**Scope:** isolated Clone Concierge only. Master and production are outside this controller's authority.

## Simplified design decision

Use **one internal guarded-test window**, not a separate open/close gate for every subsystem. The following are preflight controls, not independent gates:

1. Clone owner identity and authorization.
2. Clone service/database isolation plus Matrix/data and agent permission boundaries.
3. Safe execution/quarantine readiness plus audit/recovery readiness.

Each preflight must return a verified pass from the real Clone adapter. A missing, false, or unknown result blocks the window. Individual services retain their normal permissions and safety enforcement; the supervisor does not bypass them.

The **outside-in Internet source gate remains a separate hard-deny**. It is forced closed before opening, excluded from the test window, and checked again at close. The supervisor must never open it.

## Window lifecycle

- Owner authorization is checked by the backend, not by a caller-supplied boolean.
- Default window: 15 minutes; hard maximum: 30 minutes.
- A durable snapshot of regular Clone mode is recorded before opening.
- The backend opens one guarded internal test window only after all preflights pass.
- Any open failure triggers close, regular-mode restoration, and an external-source hard-close attempt.
- Owner close or expiry closes the test window, restores regular Clone mode, and verifies the external-source gate remains closed.
- Failed restoration is recorded as a failure and must not be described as a successful return to regular mode.
- Startup/periodic recovery must reconcile expired or interrupted windows using durable records.

## Required backend integration before runtime activation

- Durable, atomic Clone-only window/snapshot/audit storage.
- Actual owner authentication and authorization; no agent self-elevation.
- Real implementations for all five required preflight results in clone_supervisor_gate_controller.py.
- Atomic open/close and regular-mode restoration, including worker/queue routing and test-only service permissions.
- Hard deny on the outside-in Internet source at the actual network/egress enforcement point, not merely in this controller.
- Startup and periodic expiry recovery, plus alerts for incomplete restoration.
- Tests for each preflight pass/fail/unknown, owner denial, concurrent window denial, open failure, close failure, restart recovery, audit integrity, normal-mode restoration, and external-source bypass attempts.

## Current status

The feature branch now contains a simplified controller contract and fake-backend unit tests. The former separate auth, database, Matrix, agent, audit, worker, scanner, and Connection Checker gate list has been collapsed into grouped preflight controls behind one internal test-window control. The outside-in Internet source remains separately closed.

**Not yet complete:** durable backend, real gate/preflight adapters, actual owner authentication endpoint, egress-level hard deny verification, startup recovery, and CI/runtime acceptance. This is not active live gate control and must not be deployed or treated as complete.


## Owner operating note — manual external-gate sequence

**The outside-in external source gate is a manual owner-operated control, not a supervisor-operated gate.** For an approved test session:

1. The owner manually opens the external source gate immediately before testing begins and before the internal guarded-test window is opened.
2. The owner then starts the internal guarded-test window. The supervisor must not open, close, or otherwise control the external gate.
3. Immediately when testing is finished, the owner manually closes the external source gate and returns it to its normal operating state. This close must happen directly after testing, not be deferred until later.
4. The internal test window is then closed/restored and the system verifies normal Clone operation and that the external gate is closed. If the external gate cannot be confirmed closed, treat the session as failed/unsafe and keep further testing blocked.

This sequence is a documented manual prerequisite and closeout requirement. It does not authorize unattended external access, automatic opening, or bypass of source-level controls. Record the owner, open/close timestamps, gate state evidence and any failure in the test audit. No live gate is opened by this documentation change.
