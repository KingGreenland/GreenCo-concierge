# Master Coordinator Work-Order Queue

## Purpose
This module adds a durable PostgreSQL queue for the master Concierge. It is separate from web request handling and from federation message delivery.

## Lifecycle
- queued: eligible for an allow-listed adapter.
- processing: atomically claimed with a worker lease and heartbeat.
- blocked_approval: requires explicit approval before dispatch.
- retry_wait: failed or expired lease; bounded exponential backoff.
- completed: adapter returned a structured result marked verified.
- dead_letter: retry limit reached; requires review.

Dependencies are UUID work-order IDs. A job is eligible only after all dependencies are completed. Duplicate idempotency keys return the existing row.

## Safe first adapter
The initial default adapter is the existing discrepancy assessor in concierge_evolution_coordinator.py. It creates advisory assessments only. It does not edit code, execute payload text, approve spending, deploy, publish, or change permissions.

Other domains remain queued until a dedicated reviewed adapter is registered. Video work remains a separate program and requires its own adapter contract.

## Starting the worker
The worker is opt-in. Configure GREENCO_COORDINATOR_WORKER_ENABLED=true only on the isolated test environment after validating the queue database and adapter, then run `python coordinator_work_orders.py`. Do not enable it in production. This code change does not create or deploy a separate Render worker service.

## Training
The coordinator training examples table stores expected routing/priority and observed outcomes for supervised evaluation. Recording examples does not train model weights. Start with synthetic tasks and human-reviewed expected labels, then move to isolated real tasks with evidence attached.

## Tests
Run `python -m unittest tests.test_coordinator_work_orders -v`. The 1,000-item test is synthetic and in-memory. It validates deterministic dispatch behavior; it does not prove PostgreSQL throughput or live worker deployment.
