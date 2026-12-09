# System and Web-Server Administration

**Domain:** system administration, cloud operations, web hosting, security, reliability  
**Audience:** beginner to advanced operators  
**Status:** GreenCo-authored operational baseline. Platform-specific procedures must be checked against current provider documentation and service configuration.

## 1. Objectives and environments

System administration maintains secure, available, recoverable computing environments. Web-server administration adds HTTP delivery, TLS, routing, application runtime, caching, and request observability. Priorities: protect data and identities; preserve availability; make changes reproducible; detect failures quickly; prove backups can be restored.

Identify each environment as development, test/staging, or production. Production changes require a reviewed change record, tested artifact, rollback plan, owner, and explicit authorization. Never use production credentials in test.

## 2. Inventory and baseline

Maintain an asset register: service ID, name, purpose, owner, environment, region, runtime, operating system, dependencies, network exposure, data classification, backup method, monitoring, support window, and lifecycle state.

Manage configuration as code where practical. Store non-secret settings in version control; store secrets only in a secret manager or protected environment variables. Never place passwords, tokens, private keys, database URLs, or payment credentials in source code, issue comments, logs, or browser-visible files.

Pin supported versions for operating system, language runtime, application dependencies, database, web server, and container base images. Patch according to risk and support status. Test critical updates in non-production first.

## 3. Identity and privilege

Give every human and service its own identity. Apply least privilege and role separation; do not share administrator accounts. Require MFA for privileged accounts. Prefer short-lived, scoped credentials and managed identity. Separate build, deploy, runtime, database, and read-only monitoring permissions. Review access periodically and revoke unused identities promptly.

Use SSH keys or managed remote access rather than password-based public administration. Restrict management ports to trusted paths. Do not expose database ports publicly unless documented and protected by strict source-IP controls.

## 4. Linux and Windows operations

For Linux, understand service managers (commonly systemd), package repositories, users/groups, file ownership and permissions, firewall controls, journaling, storage mounts, scheduled tasks, process/resource inspection, and secure remote administration. Commands and file paths differ by distribution and release.

For Windows Server, understand roles/features, service control, Event Viewer, PowerShell, Active Directory where used, Group Policy, Windows Firewall, patching, certificate stores, and backup/recovery. Follow documentation for the exact Windows Server version.

Routine cycle: check service health/capacity; review security advisories and patches; inspect authentication/error logs; verify backups and restore-test schedule; review certificate expiry, DNS, storage, and database capacity; reconcile inventory and permissions; record changes and exceptions.

Never copy a tutorial command without confirming OS version, privilege, target host, and impact. Prefer dry-run or read-only commands first.

## 5. Web-server and reverse-proxy architecture

A common path is DNS → edge/CDN or load balancer → TLS termination → reverse proxy/web server → application process → database/internal services.

The web server should accept only required hostnames/protocols; redirect HTTP to HTTPS where appropriate; use maintained TLS settings and certificate renewal; forward only required headers and sanitize untrusted forwarded headers; set request body/header/timeout/connection limits; apply safe upload controls; set compatible security headers; avoid exposing directory listings, source files, debug pages, or secrets; and redact sensitive data from logs.

The application must bind to the platform-provided interface/port and implement a health endpoint that tests meaningful readiness without leaking secrets. Liveness asks whether the process is alive; readiness asks whether it can serve requests. Never expose environment variables or stack traces through health endpoints.

## 6. Containers and cloud services

Container images should be minimal, reproducible, patched, pinned to known base versions, and run as non-root when feasible. Keep secrets outside image layers. Use read-only filesystems and drop capabilities where supported. Scan dependencies/images and generate an SBOM for released products.

For managed cloud services, understand plan limits, region, autoscaling, sleep/suspension behavior, ephemeral filesystem, persistent disk, networking, deployment trigger, health checks, environment variables, logs, and billing/expiration. Do not assume files written to an ephemeral container survive restart or redeploy. Store durable application data in a managed database or approved persistent storage.

GreenCo Render rules: keep feature testing on greenco-concierge-evolution-test; production greenco-concierge is a separate target; test service uses manual deploys; verify exact commit SHA and final live status; preserve free-plan constraints; do not upgrade or add paid resources without founder approval; do not widen database IP allowlists just to enable a one-off tool connection; verify health, startup logs, request status, and database connectivity from service runtime after each deployment.

## 7. Monitoring and incident response

Monitor availability, latency, error rates, CPU, memory, disk, database connections, queue depth, restarts, TLS expiry, and bandwidth. Define thresholds and alert routing. Use correlation IDs without logging sensitive request bodies.

Incident procedure: declare and assign lead; protect people/data and contain; preserve evidence; identify affected services/users/data/time; apply reversible mitigation; communicate verified facts; restore known-good release or backup if needed; test recovery and reconcile data; record root cause and corrective actions.

Never disable authentication, authorization, TLS, or audit logging as a general troubleshooting shortcut. Use narrowly scoped test identities and documented temporary exceptions.

## 8. Backup, recovery, and continuity

Define recovery point objective (RPO) and recovery time objective (RTO) per data class. Back up databases, configuration, source code, object storage, encryption-key recovery material, and critical business records. Keep a protected copy isolated from the primary failure domain. Encrypt backups and restrict restore access.

A backup is not verified until a restore test succeeds. Test point-in-time recovery where supported, application compatibility, data integrity, and post-restore access controls. Record test date, recovery duration, missing-data window, and corrective actions.

## 9. Capacity and performance

Measure before scaling. Establish normal CPU, memory, I/O, database connection, latency, and request-rate baselines. Optimize expensive queries, N+1 access, unbounded logs, synchronous background work, and excessive concurrency before increasing resources. Keep background work bounded and separate from interactive chat.

## 10. Change and release checklist

Confirm environment and target service; record commit/artifact/dependency lock; pass CI and security checks; review secrets and data boundaries; ensure migrations are backward-compatible or have tested rollback; pass health/smoke tests; inspect logs/metrics; identify rollback artifact/operator; obtain separate explicit production approval.

## 11. Authoritative references

- Ubuntu Server: https://ubuntu.com/server/docs/
- Microsoft Learn: https://learn.microsoft.com/
- NGINX: https://nginx.org/en/docs/
- Apache HTTP Server: https://httpd.apache.org/docs/
- Docker: https://docs.docker.com/
- Render: https://render.com/docs
- PostgreSQL: https://www.postgresql.org/docs/
- NIST Cybersecurity Framework: https://www.nist.gov/cyberframework
- NIST SSDF: https://csrc.nist.gov/pubs/sp/800/218/final

**Scope note:** exact commands, firewall rules, TLS settings, service files, and recovery procedures must be validated against the actual host, OS release, provider, and application.