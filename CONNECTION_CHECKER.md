# Connection Checker temporary implementation

## Components
- `connection_checker_store.py`: PostgreSQL sessions, transfer states and append-only event log. Runtime routes perform read-only schema checks only; schema creation is a separately reviewed migration.
- `connection_checker_fetch.py`: outbound HTTPS-only fetch with DNS resolution checks, IP pinning, TLS hostname verification, redirect revalidation, 3-redirect limit, 15-second connection timeout, 5 MiB response cap, and MIME allowlist.
- `connection_checker_quarantine`: durable PostgreSQL byte storage with SHA-256 and pending review state.
- Owner-only endpoints are under `/api/admin/connection-checker`.

## Lifecycle
Activate a session; enqueue multiple URLs; fetch each; every completed file is recorded to quarantine and linked to its transfer. Seal only after no more requests are expected. Auto-close occurs after sealing and all transfers are registered/quarantined or failed. Manual close requires the owner session and refuses to close while any transfer is requested or transferring; seal the batch and wait for terminal states instead.

## Quarantine and knowledge admission
Fetched content is stored as untrusted bytes in quarantine and is not executed, parsed into instructions, indexed, or made searchable. A quarantined transfer is not a Librarian/Matrix registration; it is only a quarantine record with URL and hash metadata. An owner can reject a quarantine item. The approval route is wired to the existing ClamAV INSTREAM adapter and approves only an explicit clean result. The daemon must be owner-configured through CLAMD_HOST/CLAMD_PORT, resolve exclusively to private or loopback addresses, pass a reachability check, and detect the harmless EICAR test signature before gate activation or any fetch; missing, unreachable, stale/broken, or public/mixed DNS targets fail closed. The owner status endpoint reports this readiness without exposing credentials. Even after a clean scan, approval here is only quarantine review and does not bypass the knowledge matrix's independent source-rights/license approval. Librarian ingestion remains a separate step and must still enforce the matrix's approved-storage/public-domain/internal policy.

## Operational constraints
This is a temporary controlled fetch path, not a firewall. It does not change inbound ingress or database network policy. No hosting-provider access is required for its internal policy tests. Outbound access is only performed when the owner calls the fetch action. There is no automatic crawler or background worker. The current deployment remains untouched until separately approved.
