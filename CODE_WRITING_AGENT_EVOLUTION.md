# Governed Code-Writing Agent Evolution

## Purpose
The GreenCo Code-Writing Agent should improve as the site gains capabilities and receives task outcomes. The loop is: capture a minimal learning signal, measure capability gaps, propose a scoped improvement, review it, build and test it in isolation, then stage a versioned change for human review.

## Implemented in this stage
- `self_improvement.py` validates and records bounded task outcome signals in process memory.
- It calculates per-domain gap scores from completed, partial, blocked and failed outcomes.
- It creates reviewable improvement proposals and blocks proposals that declare protected security, identity, payment, privacy, legal-release or production-deployment controls.
- Owner approval can authorize only an isolated build stage. It never authorizes production deployment.
- Raw prompts, source code, personal information and secrets are not accepted as learning data by this initial signal API.

## Current limitations
This is the governed learning/proposal foundation, not an autonomous model-backed coding agent. Signals and proposals are currently process-memory only and disappear on restart. It does not train model weights, persist user-specific learning, generate source code, run code, create sandboxes, install dependencies, open pull requests, or deploy. No model provider or sandbox is configured by this code.

## Required next stages
1. Add tenant-scoped durable storage, consent, retention and deletion controls.
2. Connect an approved model provider through a narrow adapter; keep provider keys in server-side secrets.
3. Use ephemeral isolated sandboxes with no production credentials, restricted network egress, resource/time limits, dependency pinning and artifact scanning.
4. Add unit/integration/security tests, secret and dependency scanning, reproducible build artifacts and signed provenance.
5. Create a draft branch/PR only after tests pass; require owner approval for merge and separate deployment approval.
6. Feed verified outcomes and explicit user feedback into per-user preference memory only with consent; never train a shared model on private tenant data by default.

## Non-negotiable boundaries
The agent may discover alternatives, write adapters, repair code, and improve GreenCo-owned workflows. It must not bypass platform-holder SDK/certification requirements, licensing, access controls, privacy/consent, security controls, financial permissions, legal review, or human release approval. It cannot grant itself permissions, alter its own guardrails, spend money, collect payments, publish products, or deploy itself.
