# Coordinator governance

Every logical coordinator has an independent operating policy and a measured performance history.

## Per-coordinator policy
- `max_active_workloads` is the coordinator's hard routing ceiling and cannot exceed its tested capacity.
- `assigned_user_ids` contains opaque GreenCo member IDs only. Do not put names, email addresses, passwords, payment details, or credentials here.
- `allowed_domains` restricts the work domains the coordinator may receive.
- `assigned_scopes` remains the program/task scope restriction stored on the coordinator node.
- Empty user assignment means domain-scoped shared availability; a non-empty list restricts the coordinator to those member IDs.

## Performance history
Each workload outcome is stored as an append-only record with coordinator ID, workload ID, optional opaque member ID, domain, outcome, optional quality score and latency, and bounded diagnostic metadata. The summary endpoint reports completion/failure/cancellation/reassignment counts, average quality, and p95 latency.

## Endpoints
All endpoints require administrator authentication and same-origin POST protection:
- `GET /api/admin/coordination/governance`: assignments and performance summaries.
- `POST /api/admin/coordination/assign`: configure a coordinator workload ceiling, member assignments, and allowed domains.
- `POST /api/admin/coordination/performance`: append a performance record.
- `POST /api/admin/coordination/route`: test a member/domain/scope routing decision against policy and capacity.

## Authority
These records and routes are advisory operational controls. They do not elevate a child coordinator above the master Concierge. The master remains the matrix authority and may retain, redirect, pause, or decline work. No external provider call, source write, permission change, payment, merge, or production deployment is authorized by coordinator policy.
