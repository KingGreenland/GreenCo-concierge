# GreenCo PostgreSQL continuity runbook (Free Render database)

> **Historical record / not current authorization:** this runbook describes a previously reported Render database. It does not establish that the database is the isolated Clone database. Do not open its IP allowlist, copy its external URL, run the manual `pg_dump` steps, or restore any data unless the owner separately authorizes that exact database and target. The current Clone backup helper is restricted to owner-attested Clone source/target host, name, and port values; no live backup or restore has been authorized or performed.
Date: 2026-12-04
Database: greenco-concierge-db
Database ID: dpg-dc8464h5efls73a8u210-a
Expiration reported by Render: 2027-01-01T16:10:58Z

## Why this is urgent
Render Free Postgres databases expire 30 days after creation. Render states that Free Postgres has no managed backups or point-in-time recovery. After expiration, the database is inaccessible unless upgraded; after the 14-day grace period, Render deletes it. Do not assume the database will remain accessible after January 1.

## Safest no-purchase export path
1. Open the database in the Render Dashboard: https://dashboard.render.com/d/dpg-dc8464h5efls73a8u210-a
2. Open Networking. Add only the public IP address of the computer that will run the export. Do not use 0.0.0.0/0. The current allowlist is empty.
3. Open Info and copy the External Database URL. Treat it as a password: do not paste it into chat, GitHub, tickets, or logs.
4. On a trusted computer with PostgreSQL client tools installed, store the URL in a shell variable without echoing it:
   - macOS/Linux shell: `read -s -p 'External Database URL: ' DATABASE_URL; export DATABASE_URL; echo`
   - Then run: `pg_dump --dbname="$DATABASE_URL" --format=custom --no-owner --no-privileges --file=greenco-concierge-2026-12-04.dump`
5. Check the archive listing: `pg_restore --list greenco-concierge-2026-12-04.dump`
6. Store the dump in encrypted, durable storage outside Render and outside this Git repository. Keep a second copy in a separate secure location.
7. Remove the temporary IP allowlist entry after export.
8. Restore the dump into a disposable local PostgreSQL database and verify tables and row counts before declaring the backup tested. Never restore over the source database.

## Current Clone safety gate

The repository backup helper is now restricted to the isolated Clone service. It requires the exact owner-verified Clone database host/name/port, `GREENCO_CLONE_DB_ISOLATED=true`, and a separate operation-specific owner approval. Restore additionally requires an exact, separately configured non-production target and a backup manifest attesting the Clone source identity. These checks do not authorize a backup or restore; no live backup or restore was performed during the current Clone development work.

## Important limits
- The Render hosted database query connector cannot reach this database while its IP allowlist is empty; Render's hosted MCP service does not provide an allowlistable source IP. This is a tooling/network limitation, not proof that the application cannot connect over Render's private network.
- Do not broaden the database allowlist to all IPv4 addresses just to make a tool work.
- This runbook does not authorize a paid database upgrade, new paid services, or any other purchase. Any paid continuity option requires the owner's explicit approval.
- Do not store a real database URL, password, dump, customer record, or private key in GitHub.
- A successful pg_dump and archive listing are not a complete restore test. Record the restore result separately.
