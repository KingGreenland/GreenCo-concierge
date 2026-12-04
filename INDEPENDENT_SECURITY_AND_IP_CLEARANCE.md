# Independent Security and Intellectual Property Clearance

Status: Implemented database/API/administrative gate scaffold; independent GPT runtime and production/manufacturing integration are not yet live. No patent application, assignment, purchase, license, legal opinion or clearance is created by this software.

## Purpose and independence

GreenCo establishes an independent Security and IP Review function, separate from the Project Director and product-creation agents. It reviews customer confidentiality, website/security exposure, invention ownership, patent/prior-art research evidence, IP protection disposition and production-release readiness.

The independent reviewer must use a separately deployed service identity, separate credentials, separate audit trail and least-privilege access. It must not share production, payment, customer-account or manufacturing credentials. It must not be able to modify product designs, submit patent filings, sign contracts, spend money, publish listings, release manufacturing jobs or alter customer records. It may read only the case metadata and evidence references required for review. Access to confidential invention documents requires explicit customer authorization, an approved encrypted document repository and scoped read-only access.

The application exposes a distinct internal review endpoint protected by `IP_GUARD_TOKEN`, separate from `ADMIN_TOKEN`. The independent service may record only its own review result and evidence reference. Administrators cannot set the independent-review result through the normal admin endpoint. The independent model/provider API key is not configured; the reviewer service is not yet running. Never describe it as active until deployed, authenticated and tested.

## Mandatory product IP case

Every new product must have a private IP clearance case before production release. The case records:
- GreenCo product reference and product name;
- creator reference and inventorship/ownership chain;
- selected protection route and applicable jurisdictions;
- patent/prior-art search status and evidence;
- whether the IP protection package was presented to the creator;
- patent filing, patent assignment/acquisition, license or qualified-counsel-approved non-patent disposition;
- evidence reference for the selected rights;
- ownership/assignment/license verification;
- confidentiality and access review;
- public disclosure and patent timing review;
- qualified patent counsel freedom-to-operate review and evidence;
- implementation of the approved protection measures;
- independent security/IP review result and evidence;
- explicit creator/owner approval;
- append-only case event history and final gate decision.

Protection routes include patent application, purchased/assigned patent rights, patent license, trade secret, copyright/design rights, other counsel-approved protection or a documented counsel-approved conclusion that no patent route is appropriate. A patent must not be filed or purchased merely to satisfy a checkbox. Patentability, ownership, scope, novelty, validity, infringement and freedom to operate are legal questions requiring qualified patent counsel. A patent application is not a granted patent and does not itself establish freedom to operate. Rights are territorial and claims-specific.

For any patent route, record the application/asset/assignment/license reference, relevant jurisdictions and legal review evidence. For a non-patent route, require counsel's written rationale and evidence. Do not disclose or publish patent-sensitive details before counsel reviews filing strategy and timing. Patent publication can itself disclose technical information; public discoverability and patent disclosure are separate decisions.

## Production gate

The server-side decision is fail-closed. Production release is blocked unless all conditions are satisfied:
1. Patent/prior-art search recorded complete.
2. IP protection package presented to the creator.
3. Filing, acquisition, license or counsel-approved alternative documented.
4. Evidence reference exists.
5. Inventorship, ownership, assignment or license rights verified.
6. Confidentiality/access review complete.
7. Public-disclosure/patent-timing review complete.
8. Qualified freedom-to-operate review recorded as clear.
9. Patent counsel evidence reference recorded.
10. Protection implementation verified.
11. Independent reviewer records a pass using the separate credential boundary and supplies an evidence reference.
12. Creator/owner approval recorded.

A missing case or any unmet condition returns blocked with explicit reasons. This IP gate is necessary but not sufficient: product safety, engineering validation, regulatory compliance, funding, customer authorization, manufacturer acceptance and other production controls remain separate required gates. Existing code currently exposes an authenticated release-readiness check; it does not yet issue or execute a factory production order.

## Audit and evidence handling

IP case metadata is stored in the GreenCo database. Each create/update/independent-review action creates an append-only event. The application stores evidence references, not patent drawings or source files. Confidential files must remain in a separate approved encrypted repository with customer-specific access controls, encryption, retention/deletion policy, audit logging, backups and incident response.

Never put invention secrets, unpublished claims, customer source code, credentials or confidential manufacturing details in public forms, public model prompts, general logs or platform examples. No cross-customer training or sharing without explicit rights and consent.

## Independent security reviewer duties

The separate reviewer assesses:
- tenant isolation and authorization boundaries;
- least privilege, secret handling and service-to-service authentication;
- public routes, upload paths, integrations and dependency changes;
- confidential-data exposure and disclosure risk;
- audit integrity and evidence provenance;
- patent research completeness and IP disposition records;
- unexplained changes, access anomalies and attempted bypasses;
- whether the product can advance to the next controlled workflow stage.

The reviewer returns structured findings with severity, evidence, uncertainty, affected product/version, required remediation and a clear pass/block recommendation. It must not claim to provide legal advice or replace patent counsel. Human security and legal professionals retain final authority for consequential findings.

## Current implementation

Implemented in repository:
- PostgreSQL `ip_clearance_cases` registry and `ip_clearance_events` audit history;
- fail-closed clearance calculation in the database layer;
- authenticated administrator create/list/update APIs;
- separately authenticated internal independent-review API;
- authenticated production-release readiness check;
- noindex administrative IP clearance console linked from the admin page.

Not yet implemented/live:
- `IP_GUARD_TOKEN` secret configuration;
- independent GPT/model API credentials and separate deployed service;
- encrypted evidence vault and document ingestion;
- automated patent database search, patentability or freedom-to-operate analysis;
- qualified patent attorney workflow, filing/purchase/license transactions;
- manufacturing system integration that enforces the check at every production-order endpoint;
- customer accounts and customer-facing IP approval workflow.

The current production gate is a server-side readiness check. Before a production-order API or manufacturer connector is enabled, every such path must call the same gate and reject release unless it returns allowed=true. Do not create a parallel bypass.


## Separate GPT reviewer worker

A separate worker entry point, `ip_guard_service.py`, is now included. It polls the main Concierge's least-privilege internal review queue, performs a deterministic evidence-completeness precheck, and only then calls the OpenAI Responses API with web search and a strict JSON output schema. It reviews non-secret case metadata and public sources only. It does not receive confidential drawings, source files, passwords, private keys or full patent documents. It records a structured summary, public source URLs, response reference and pass/block result through the separately authenticated internal endpoint.

Required environment variables on the separate worker:
- `OPENAI_API_KEY`: secret API key for model calls; never place in browser code or repository.
- `OPENAI_MODEL`: optional model identifier; defaults to `gpt-6.2-astra`.
- `MAIN_SERVICE_URL`: base URL of the Concierge application.
- `IP_GUARD_TOKEN`: high-entropy service-to-service secret configured separately on the main application and reviewer worker.
- `IP_GUARD_POLL_SECONDS`: optional polling interval, minimum 120 seconds, default 300.

The worker health endpoint reports whether configuration is present. It does not start making successful reviews without the required secrets. Model/API calls can incur charges; the worker must not be deployed or activated until API spending limits, model choice, data processing terms, privacy review and explicit owner approval are in place. No API key or IP_GUARD_TOKEN has been configured in the current deployment, and the separate worker is not running.

The main service resets the independent review to pending whenever an administrator changes case evidence, forcing a fresh review. Only the separate reviewer credential can write the independent status, summary, source list and response reference. If the model is unavailable, the result is incomplete, or a public source cannot be verified, the case remains blocked.


## December 4 delivery and release integration checkpoint

- The authenticated owner endpoint `GET /api/admin/production-release-check/{product_id}` returns the database-backed fail-closed IP decision. It returns 401 without owner authentication and 503 when the IP registry database is not configured.
- This endpoint is a readiness/decision API, not a manufacturing-order or public-publishing endpoint. The repository currently has no live factory-order, public product publishing or vendor release action wired to it; those connectors must call the same database decision before any such action is introduced.
- Customer delivery-manifest acceptance and artifact delivery remain separate from production/public-release authorization. A customer accepting their files does not clear IP, safety, legal, manufacturing or publication gates.
- The independent reviewer worker remains inactive until separately deployed with owner-approved model/API usage, separate credentials, health monitoring and end-to-end tests. Do not treat the source file or pending queue as a running reviewer.
- No patent search, filing, purchase, license, legal opinion or IP clearance is performed by this code. Qualified counsel and the creator/rights holder retain authority.
