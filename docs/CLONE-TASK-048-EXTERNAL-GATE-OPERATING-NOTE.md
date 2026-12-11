# CLONE-TASK-048 — Owner-operated external gate sequence

**Classification:** TESTING FEATURE — isolated Clone internal testing only.

**Owner side note / required operating sequence:**

The outside-in external source gate must be manually opened by the owner immediately before testing begins and before the internal guarded-test window is opened. The supervisor must never open or control this external gate.

Immediately after testing finishes, the owner must manually close the external gate and restore it to normal operating functionality. Do not defer closure. The internal guarded-test window must then be closed/restored, and the final state must verify normal Clone operation and the external gate closed. If closure or normal-state verification fails, record the failure and block further testing.

The audit must record the responsible owner, open and close timestamps, observed gate states, verification evidence, and any exception. This is a manual prerequisite/closeout rule, not authorization for unattended external access or automatic gate opening.

**Current status:** Documentation only. No external gate was opened, no runtime setting was changed, and no live testing was performed by this update. Durable backend, real preflight adapters, owner authentication, egress-level verification, recovery and exact-head CI acceptance remain open under CLONE-TASK-048.


## Boundary clarification — physical gate is separate

The “outside-in external source gate” in this note means the **Librarian Connection Checker digital session gate** for controlled information acquisition. It is not the physical outside access-control gate at the site.

The physical outside access gate is separately inventoried as `OUTSIDE-ACCESS-CONTROL`, with desired/default CLOSED and actual state UNKNOWN until verified feedback. It is not operated by the Librarian, the supervisor, or this note's manual source-ingress procedure. Its hardware adapter remains unregistered and the physical commissioning record remains OPEN.
