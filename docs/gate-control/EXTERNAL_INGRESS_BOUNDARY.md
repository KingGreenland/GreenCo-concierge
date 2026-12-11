# Clone External Ingress Boundary

**Scope:** Clone Concierge only. Master/production is excluded and remains untouched.
**Control issue:** #216
**Status:** Architecture requirement recorded; implementation and runtime verification OPEN.

## Normal external entry

- The designated main internet feed-in is the only gateway permitted for normal external ingress into the protected Clone environment.
- Its actual service identity, network endpoint, Gate ID, controller, and physical/virtual location must be discovered and verified. Do not assign it one of GATE-0001–GATE-0037 by assumption.
- All other external ingress paths are disabled by default. No secondary route, agent, tool, callback, alternate hostname, tunnel, or fallback may silently bypass the designated gateway.
- The gateway must authenticate and inspect incoming traffic, validate source and destination, apply policy and content/security filtering, record an auditable decision, and reject or quarantine untrusted or malformed traffic before it reaches Matrix, agents, or internal services.
- Internal agent-to-agent and service-to-service communication remains inside the protected environment and uses explicitly authorized internal routes. Internal traffic must not be exposed as an external ingress path.

## Emergency access

- Emergency access is exceptional, narrowly scoped, time-limited, explicitly authorized, and logged.
- It must automatically expire/close and must not become a standing secondary ingress route.
- Failed, expired, unauthenticated, conflicting, or unverified emergency requests fail closed.
- Recovery access must preserve a separately documented safe recovery method; do not delete safety/recovery routes merely to simplify routing.

## Distinguish gateway from program gates

The main internet ingress gateway is a network trust boundary. The 37 baseline gate records are not presumed to be that gateway. Each program/service gate remains owned by its associated program and follows the diagnostic-first commissioning workflow. Record the gateway as a distinct asset once its real identity is verified; then reconcile whether it belongs in the 37-gate inventory or is an additional gate.

## Acceptance requirements

1. Inventory every externally reachable ingress route and its owner, endpoint, identity, and purpose.
2. Prove that only the designated main internet gateway accepts normal external ingress.
3. Prove alternate external routes are denied, including direct-to-service, callback, tunnel, and stale endpoint cases.
4. Verify inspection, authentication, policy filtering, quarantine/rejection, audit evidence, and fail-closed behavior.
5. Verify internal agent/service communication uses authorized internal paths and cannot be reached directly from outside.
6. Verify emergency access authorization, scope, expiry/automatic closure, audit trail, and recovery behavior.
7. Run isolated negative, regression, and cross-boundary tests; retain exact test evidence and reviewed configuration diff.
8. Keep the task OPEN until source, tests, and the approved non-Render runtime evidence agree. No Render use is authorized by this specification.

This document records a design requirement only. It does not claim that any network route, firewall, gateway, controller, or deployed service has been changed or verified.
