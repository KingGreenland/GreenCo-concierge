# GreenCo Guard: File Integrity, Threat Defense and Recovery

## Purpose and scope
GreenCo Guard is a program-specific integrity and recovery layer for trusted application files and generated project artifacts. It complements (and does not replace) host endpoint detection and response, operating-system patching, network controls, database backups, provider-side malware scanning, and human incident response.

## Implemented in this branch
- Reuses the existing private-network-only ClamAV INSTREAM scanner. A scanner outage, missing scanner, invalid response, or oversized file fails closed.
- Creates snapshots only after a clean malware scan.
- Stores content-addressed recovery blobs and HMAC-authenticated manifests. A secret of at least 32 bytes is required; the key is never stored in the manifest.
- Verifies manifest authentication, file size and SHA-256 before restoration.
- Re-scans recovery content with the current scanner before restore.
- Uses atomic replacement and restrictive file permissions for snapshots/restores.
- Rejects symlink targets, non-regular files, path traversal and targets outside the trusted application root.
- Quarantines suspicious or unscannable content without deleting it.
- Provides an integrity check and a health/capability status function.

## Integration and operational limits
This module is intentionally not wired to run automatically on Render or in the production request path. The application currently has no verified private durable recovery volume or managed secret configured for this component. Do not store the recovery root on an ephemeral container filesystem and assume it is a backup. Configure a private persistent disk or approved external backup store, set GREENCO_GUARD_KEY through the secret manager, and provision ClamAV as a private service before enabling scheduled scans or restore workflows.

The current scanner checks known signatures; it is not a behavioral EDR engine and cannot promise detection of every novel malware family. A clean scan is not permission to execute a file, trust its instructions, expose it to an AI agent, or deploy it. Treat all uploaded files as untrusted data. Keep backups isolated and access-controlled. For ransomware resilience, retain immutable/off-host copies and test restores periodically.

## Suggested release gates
1. Recovery storage is durable, private, access-controlled and outside the application root.
2. GREENCO_GUARD_KEY is provisioned as a secret and rotation/recovery is documented.
3. ClamAV is provisioned privately, updated with current signatures, and its network route is tested.
4. Snapshot/restore tests pass against the real deployment storage.
5. Backup retention, alerting, incident ownership and restore authorization are defined.
6. Application startup and release pipelines call integrity verification on an explicit allowlist of trusted code/config files.
7. A separate review approves any automation that quarantines or restores files in production.

## Safety model
- No automatic deletion.
- No automatic production restore.
- No execution of scanned or restored content.
- No release/deploy authorization based solely on malware scan results.
- No purchase, paid provider activation or Render configuration change is performed by this code.
