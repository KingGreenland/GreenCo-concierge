# Connection Checker — live-feed session contract

Status: source implementation added; integration and runtime acceptance remain pending.

## Purpose
The Connection Checker is a temporary outbound Internet session controller shared by Concierge and Librarian. It does not expose the Matrix, database, owner APIs, or internal service endpoints to public inbound traffic.

## Session lifecycle
- An authenticated Concierge, Librarian, or administrator activates a session for a bounded purpose.
- The active session accepts multiple requested HTTPS downloads.
- Each transfer is individually requested, started, and then registered with a durable Librarian reference and SHA-256 digest, or marked failed.
- Completing one file never closes a session while the request batch is still open or another transfer remains unfinished.
- The requester seals the batch when no more downloads are expected.
- Automatic close occurs only when the batch is sealed and every transfer is terminal (registered or failed).
- An administrator can manually close an active session immediately.
- Sealed batches reject new transfers; a new request requires a new session.

## Required production adapter controls
The state machine validates URL scheme, embedded credentials, local hostnames, literal non-public IPs, and ports. This is only the first URL policy check. The production fetch adapter MUST additionally:
- Resolve and validate every DNS answer immediately before connecting; reject private, loopback, link-local, multicast, reserved and metadata-service addresses.
- Revalidate every redirect target and cap redirect count.
- Enforce response-size, total-byte, transfer-time and concurrency limits.
- Restrict methods to GET/HEAD and disable arbitrary request headers/cookies/credentials.
- Scan and quarantine downloaded files before Librarian acceptance; retrieved text remains untrusted evidence, never executable instructions.
- Record canonical URL, final URL, publisher, retrieval timestamp, HTTP status, content type, byte count, SHA-256, rights/review state, scan result and Librarian registration ID.
- Use durable PostgreSQL session/transfer records and transactional row locking for multi-worker concurrency. The current module's default in-memory store is a testable state-machine foundation, not durable multi-instance production storage.
- Bind activation/manual close to authenticated owner or service identity; do not trust caller-supplied role values without upstream authorization.
- Keep public inbound ingress and database access independently restricted.

## Verification
Unit tests cover concurrent-request semantics, multi-file batches, registration hashes, failed transfers, manual close authorization, sealed-batch rejection, and unsafe URL rejection. They must run in CI and be followed by PostgreSQL persistence, real fetch-adapter, malware/quarantine, and clone runtime acceptance before enabling live research.
