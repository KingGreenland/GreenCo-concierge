# GreenCo Commons static hosting service

## Purpose

This is the first deployable web-hosting component for the Digital Commons. It
serves read-only static websites from isolated directories and selects a site
using an explicit hostname-to-site map.

The static host is deliberately independent of the concierge and control-plane
API. A concierge outage must not take down public static content.

## Current implementation

- Exact hostname routing from \`commons/hosting/sites.json\`.
- Separate site directories under \`commons/sites/\`.
- GET and HEAD only; no upload, administration, shell, or code-execution route.
- No directory listing.
- Rejects unknown hosts, dotfiles, traversal paths, encoded backslashes, and
  symlinks that resolve outside the selected site directory.
- Read-only container runs as a non-root user.
- Health endpoint at \`/health\`.
- Security response headers and no request-path logging.

## Local run

From the repository root:

\`\`\`sh
python commons_static_host.py
\`\`\`

Then open \`http://localhost:8080/\`. The sample host map accepts localhost.

## Container build

\`\`\`sh
docker build -f Dockerfile.static-host -t greenco-commons-static-host .
docker run --rm -p 8080:8080 greenco-commons-static-host
\`\`\`

## Add another website

1. Create a new site directory under \`commons/sites/<site-key>/\`.
2. Add an \`index.html\` file.
3. Add an exact DNS hostname mapping to \`commons/hosting/sites.json\`.
4. Review the site's content and security headers before deployment.

Site keys must contain only lowercase letters, digits, underscores, and hyphens.
Do not put credentials, private documents, environment files, or administrative
interfaces in a public site directory.

## Important limitations

This is a static-file serving pilot, not a complete multi-provider hosting
network. It does not yet provide domain provisioning, TLS certificate
management, a deployment control panel, object storage, replication, DNS
failover, user accounts, or cross-provider migration. TLS must be terminated
by a trusted hosting edge or reverse proxy. The current sample host map only
contains localhost until GreenCo chooses and verifies its public domain.

Do not describe this component as unhackable or highly available. Keep it
separate from production until it passes CI, deployment, and security review.
