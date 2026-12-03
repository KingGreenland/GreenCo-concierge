# Infrastructure Growth & Resource Management

**Status:** Advisory policy module added; provider automation is not active.

## Purpose

Give GreenCo Concierge a provider-neutral infrastructure manager that can
recommend capacity increases during demand peaks, reduce excess capacity during
quiet periods, and prepare a controlled path to traffic distribution and
recovery. The system must not make spending or infrastructure changes outside
the owner's approved limits.

## Operating model

1. Collect authenticated, timestamped telemetry: request rate, concurrent
   requests, CPU, memory, response latency, error rate, queue depth, database
   connections, health checks and provider availability.
2. Evaluate sustained load with separate scale-out and scale-in thresholds,
   cooldowns and minimum/maximum capacity bounds to prevent rapid oscillation.
3. Estimate the monthly cost of the proposed capacity before recommending it.
4. Recommend scale-out, scale-in or hold. The current policy engine is advisory
   only and always returns `execution_authorized: false`.
5. A future executor may act only on an explicitly approved provider, region,
   service, instance range and budget. It must record the request, approval,
   provider response, resulting capacity and rollback reference.
6. Route traffic only to healthy instances. Drain instances before removal.
   Keep health checks, session handling, shared rate limits, database limits
   and rollback behavior consistent across all instances.
7. When a provider or region fails, use a separately tested failover plan.
   Cross-provider failover is not the same as scaling within one Render service.

## Current Render constraints

- The current GreenCo Render service is on the Free plan and runs one instance.
- Render's built-in autoscaling requires a Pro workspace or higher; no upgrade
  is authorized.
- The app must be made safe for multiple instances before horizontal scaling.
  Its current rate limiter is process-local and is not shared between instances.
- Any attached persistent disk would constrain the service to one instance.
- The PostgreSQL database is currently a temporary Free database with a listed
  expiry of 2027-01-01. Backups, restore testing and durable database planning
  must precede production scaling.
- Render scaling within a service does not automatically provide multi-region
  or cross-provider failover.

## Guardrails

- Initial capital ceiling: $300. No purchase, plan upgrade, paid instance,
  subscription, provider commitment or API spend without explicit owner approval.
- Maintain owner-approved provider/region allowlists and minimum/maximum
  instance counts.
- Enforce a monthly spend ceiling before scale-out. If projected cost exceeds
  the cap, hold capacity and alert the owner rather than spending.
- Never scale below the approved minimum or above the approved maximum.
- Never automatically change database plans, storage, networking, DNS,
  credentials, firewall rules or security policy.
- Never move confidential customer or IP data to a new provider/region without
  security, privacy and owner approval.
- Log every recommendation and any later approved action. Keep rollback details.
- Human approval remains required for provider changes, region changes,
  budget changes, database changes and failover to a new provider.

## Implementation status

- Added `infrastructure_manager.py`: validates policy and telemetry, checks
  provider allowlist, cooldown, capacity bounds and projected monthly cost,
  then returns an advisory recommendation.
- Added unit tests for scale-out, budget blocking, scale-in, provider allowlist,
  cooldown and fail-closed execution authorization.
- No provider API credentials or infrastructure controls have been added.
- No live autoscaling, traffic shifting, server provisioning or failover is
  active. The module is not yet connected to an authenticated Concierge
  dashboard or a telemetry collector.

## Required next steps before activation

1. Run the new unit tests and full regression suite.
2. Replace the process-local rate limiter with shared rate limiting.
3. Add durable metrics and alerting, including database connection and queue
   pressure; verify health endpoints from more than one external location.
4. Establish tested database backups and restore, and resolve the expiring
   database plan without spending unless separately approved.
5. Confirm whether the service has a persistent disk and design stateless
   sessions/storage for multiple instances.
6. Add an authenticated, read-only infrastructure dashboard showing telemetry,
   recommendations, projected cost and audit history.
7. Perform load tests and verify drain, health routing, deploy rollback and
   graceful degradation.
8. Only then design a narrowly scoped provider executor with explicit owner
   approvals and hard budget enforcement.
9. Treat cross-provider/multi-region failover as a separate release gate with
   data replication, DNS/routing, secrets, privacy and recovery testing.

**Release rule:** Until all applicable gates pass, the Concierge may report
recommendations but must not change infrastructure automatically.
