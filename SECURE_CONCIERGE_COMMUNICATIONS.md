# Secure Business Concierge Communications

## Purpose and boundaries

Every participating company owns its Business Matrix and names its local Concierge. GreenCo central communicates through that company's bounded message endpoint; it does not directly control the company's equipment, employees, safety systems, purchasing accounts or bank/payment accounts.

This increment adds a durable, authenticated message inbox/outbox foundation. It is not a claim that remote connectors are already deployed or paired.

## Authentication and integrity

- A company owner or administrator creates or rotates the local Concierge endpoint credential from the authenticated company matrix.
- The raw credential is displayed once. The database stores only its SHA-256 verifier. Operators must place the raw credential in a managed secret store; never put it in source code, logs, a browser local-storage value or a public repository.
- Each remote request uses HTTPS and a bearer credential plus an HMAC-SHA256 signature.
- The signature covers the exact timestamp, nonce, HTTP method, URL path and raw request body, separated by newline characters:
  `timestamp + "\n" + nonce + "\n" + METHOD + "\n" + PATH + "\n" + BODY`
- Required headers: `Authorization: Bearer gcf_...`, `X-GreenCo-Timestamp` (Unix seconds), `X-GreenCo-Nonce` (16–128 URL-safe characters), and `X-GreenCo-Signature` (lowercase hex HMAC-SHA256).
- Requests outside the five-minute clock-skew window are rejected. Nonces are stored per company and cannot be reused. Old nonce records are pruned after 15 minutes; expired requests remain rejected by the timestamp check.
- Endpoint credential rotation immediately invalidates the previous credential. Revocation invalidates the active credential.
- All message records are scoped to one company UUID. A request addressed to a different company or Concierge is rejected.

## Message flow

1. A company owner/admin creates a local endpoint credential in Business Operations.
2. The credential is configured in the trusted central connector's secret manager (manual connector pairing is still required).
3. Central sends a signed message to `POST /api/federation/businesses/{company_id}/messages`.
4. The local service validates the credential, signature, timestamp, nonce, company and Concierge identity, then stores the message durably. Repeated message UUIDs are idempotent.
5. Company members with permitted roles view the inbox in the authenticated matrix. Owner/admin can queue a formal reply.
6. The trusted central connector polls signed `GET /api/federation/businesses/{company_id}/messages` requests to retrieve queued replies.
7. Central acknowledges each reply using signed `POST /api/federation/businesses/{company_id}/messages/{message_id}/ack`.

Inbound message JSON fields are strictly limited to `message_id`, `sender_matrix_id`, `recipient_company_id`, `recipient_concierge_id`, `message_type`, `reference_id`, `summary`, `requested_action`, and optional `created_at`. The current inbound sender identity is `greenco-central`; this is accepted only when paired with the company's endpoint credential and valid request signature.

## API setup

Company admin creates/rotates the credential:

```http
POST /api/business-matrices/{company_id}/federation/credential
Cookie: <signed-in member session>
Origin: https://<greenco-host>
```

The response contains `endpoint.credential` exactly once. Store it immediately in a secret manager.

Example signed request (client-side reference):

```python
import hashlib, hmac, json, secrets, time, urllib.request

token = "gcf_<secret-from-secret-manager>"
company_id = "<company-uuid>"
path = f"/api/federation/businesses/{company_id}/messages"
body = json.dumps({
    "message_id": "33333333-3333-4333-8333-333333333333",
    "sender_matrix_id": "greenco-central",
    "recipient_company_id": company_id,
    "recipient_concierge_id": "bizconcierge-" + company_id,
    "message_type": "quote_request",
    "reference_id": "customer-job-42",
    "summary": "Customer requests a quote for 250 aluminum brackets.",
    "requested_action": "Assess capability and return a quote proposal."
}, separators=(",", ":")).encode()
timestamp = str(int(time.time()))
nonce = secrets.token_urlsafe(24)
canonical = (timestamp.encode() + b"\n" + nonce.encode() + b"\nPOST\n" +
             path.encode() + b"\n" + body)
signature = hmac.new(token.encode(), canonical, hashlib.sha256).hexdigest()
request = urllib.request.Request(
    "https://<greenco-host>" + path, data=body, method="POST",
    headers={
        "Content-Type": "application/json",
        "Authorization": "Bearer " + token,
        "X-GreenCo-Timestamp": timestamp,
        "X-GreenCo-Nonce": nonce,
        "X-GreenCo-Signature": signature,
    })
with urllib.request.urlopen(request, timeout=10) as response:
    print(response.status, response.read().decode())
```

The same signature construction is used for polling and acknowledgements; the method, path and exact body must match the request. GET polling uses an empty body.

## Safety rules

- Message types are allow-listed. Arbitrary extra JSON fields are rejected.
- Messages carry summaries and requested human review actions, not executable payloads.
- No PLC writes, machine commands, controller downloads, machine dispatch, purchasing, invoice settlement or payment instructions are supported.
- A reply is queued for the trusted central connector; it does not itself accept a production order or authorize spending.
- Local plant safety systems and qualified operators remain authoritative.
- Deployment must enforce HTTPS, protect the database, keep credentials in a secret manager, and monitor access. Do not expose the endpoint over plaintext HTTP.
- The signed polling, inbound delivery and acknowledgement routes reject requests unless the connection is TLS or the trusted deployment reverse proxy supplies `X-Forwarded-Proto: https`. The proxy must overwrite—not pass through—client-supplied forwarding headers.
- Remote connector pairing, managed credential distribution, automated central polling and production TLS/proxy verification remain deployment/integration work.

## Current implementation status

Implemented in code: credential generation/rotation, hash-only credential storage, HMAC request verification, clock-skew enforcement, nonce replay protection, tenant-scoped durable inbox/outbox records, idempotent inbound message IDs, company-admin reply queue, signed central polling and acknowledgement APIs, tests and this protocol document.

Not yet connected: the central matrix's production connector/secret manager, automated outbound delivery, company invitation/role management, external key vault, production deployment TLS verification and operational alerting.
