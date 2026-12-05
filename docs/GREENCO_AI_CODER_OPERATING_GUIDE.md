# GreenCo AI Coder — Operating Guide

## What is implemented
The Coder is a provider-independent workflow with four stages: (1) generate a structured proposal through an injected model adapter, (2) validate every proposed path and payload, (3) run tests and checks inside a constrained OCI/Docker sandbox, and (4) return verification evidence and a fail-closed decision for independent review.

## Activation requirements
The implementation is deliberately dormant until an operator configures:
- `GREENCO_MODEL_BASE_URL`, `GREENCO_MODEL_API_KEY`, `GREENCO_MODEL_NAME` for an OpenAI-compatible chat-completions endpoint.
- `GREENCO_CODER_SANDBOX_IMAGE` set to a reviewed image pinned by `@sha256:<digest>`, containing Python and approved security/dependency tools.
- An explicit GreenCo policy allowing the estimated model cost. Defaults deny paid calls and set the cost ceiling to zero. For an approved no-cost OpenAI-compatible endpoint, set `GREENCO_MODEL_PROVIDER_PAID=false`; paid endpoints remain blocked unless `GREENCO_MODEL_PAID_ENABLED=true` and a positive `GREENCO_MODEL_MAX_COST_USD` ceiling are configured.

Credentials belong in the hosting platform's secret manager, never source control. The Coder redacts common secret-key fields and common token formats from repository context before provider submission; this is a defensive filter, not a guarantee, so callers must still exclude secrets. No credentials or paid service have been provisioned by this change.

## Sandbox controls
Docker is invoked without a shell, with networking disabled, a read-only root filesystem, dropped Linux capabilities, no-new-privileges, PID/memory/CPU limits, a non-root UID, and a temporary workspace mount. The runner refuses unpinned images. The sandbox must itself be hosted on a machine with a trusted container runtime; this is not assumed to exist in the current Render web service.

## Output and authority
A run returns the proposed files, test commands, test/security/dependency outcomes, and a release decision. Passing checks only makes the proposal eligible for human review. This implementation does not write into the repository, create commits, push branches, merge pull requests, deploy, or approve its own changes.

## Known operational limitation
The adapter implements the OpenAI-compatible `/chat/completions` protocol. Other providers require a separate adapter. A conservative static Python AST scan blocks selected high-risk imports and calls; it is not a substitute for a dedicated SAST scanner. Proposed dependency changes fail closed until an independent version, license, and lockfile review is completed. Production use should add pinned SAST and software-composition-analysis tools to a reviewed sandbox image. The first live run requires a separately approved provider, credentials, and sandbox host/image.
