# Master Concierge work-order intake

The Master Concierge and trusted specialist modules can submit structured jobs
through `coordinator_intake.submit_master_work_order(request)`. The same intake
is exposed to the signed-in administrator at
`POST /api/admin/coordination/work-orders`.

The bridge validates source, domain, objective, priority, JSON payload, stable
idempotency key, dependency IDs, and capability list before calling the existing
PostgreSQL queue. Repeated submissions with the same idempotency key return the
existing queue record rather than creating duplicate work.

Approval is required by default. A caller must explicitly set
`requires_approval: false` only for work already within its delegated,
non-consequential authority. Work requiring external infrastructure changes,
new services, costs, production changes, public release, or third-party contact
must remain approval-gated.

This intake is not an execution engine. It only records work. The coordinator
worker still dispatches to explicitly registered adapters; unregistered domains
remain queued and cannot execute arbitrary payload text. Dependency gating,
leases, retries, and dead-letter handling remain in the existing queue.
