# Clone Ingress Source Review

**Scope:** Repository source inspection only; Clone feature branch.
**Related issue:** #216
**Reviewed source:** `app.py` at the gate-audit branch head before this review document.
**Status:** FINDINGS RECORDED; remediation and runtime verification OPEN.

## Observed current listener arrangement

1. The Clone-specific parent proxy binds the configured public `PORT` on `0.0.0.0`.
2. That proxy forwards HTTP requests to `127.0.0.1:GREENCO_CLONE_INTERNAL_PORT` (default 10001).
3. The Clone child startup listener binds the internal port on `0.0.0.0`, not loopback, before the full application is imported.
4. After startup, the child reuses that listener for the full application handler.
5. The non-Clone fallback server also binds `0.0.0.0`; it is outside the intended Clone-only change scope and must not be modified as part of this task.

## Security significance

The parent proxy is the intended public front door in the Clone startup arrangement. However, the child listener's `0.0.0.0` bind means it listens on all interfaces inside its network namespace. Source inspection alone cannot establish whether the hosting platform exposes the child port to external callers or whether platform-level routing/firewall rules prevent direct access.

Therefore the single-ingress requirement is **not yet proven**. The internal listener should be evaluated for a loopback-only bind, but no bind change is made in this source-review step because the complete startup, health-check, local-callback, and test dependencies must first be traced and covered by tests.

## Required next work

- Trace every use of `GREENCO_CLONE_INTERNAL_PORT`, `PORT`, the early listener, and all local callbacks to confirm which processes require access.
- Add regression tests proving the child listener is loopback-only (if compatible with the complete startup flow) and the parent proxy remains the only intended external listener.
- Verify allowed Host/Origin handling, trusted forwarded headers, request method/body limits, and that the proxy cannot be bypassed through a direct child-port route.
- Verify the platform's configured external port mapping using an approved non-Render evidence source. Render is not authorized for inspection or testing.
- Verify that internal agent/service calls remain private and that emergency ingress expires and closes.
- Run isolated tests and record exact results. Keep all runtime and network acceptance OPEN until evidence is available.

## Explicit non-claims

No firewall, hosting route, network binding, service configuration, physical gate, or actuator was changed. No live network probe, Render operation, deployment, or external ingress test was performed. This is a source-level finding, not a vulnerability exploit or proof that the child port is externally reachable.


## Clone source mitigation recorded after review

The Clone-specific child startup listener in app.py has since been changed from an all-interface bind to a loopback-only bind (127.0.0.1). The parent proxy remains the intended public listener on 0.0.0.0 and forwards to the child over loopback. This is a source-level mitigation aligned with the existing proxy architecture. It has not been runtime-tested, platform-route-tested, or independently verified on the hosting platform; therefore single-ingress acceptance remains OPEN. The change must pass exact-head CI and approved non-Render runtime verification before it can be accepted.

The same source update adds Clone-only gate API routes. Read access requires the Clone interface bearer token; writes require HTTPS, same-origin, and an authenticated owner session. Gate control state and audit records are currently in-memory only and volatile; this does not satisfy durable operational audit requirements.
