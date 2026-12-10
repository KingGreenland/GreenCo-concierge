# Clone outbound-egress and data-flow map

**Scope:** Clone integration branch source review at commit `4f5ad04df34a9ae9c57bd843dbc38a72bdd79ed8`. This is a static code/control inventory, not runtime traffic observation or a network-firewall attestation.

## Summary

The review identified and hardened several paths that could send content outside the Clone boundary. Direct knowledge seed downloads were removed; provider clients now reject redirects and ignore environment proxies; sensitive artifact and knowledge classifications are preserved at the external model boundary; and external Render sandbox execution requires a separate owner approval.

**A global runtime egress deny policy is not proven or enforced by this source branch.** The Render web-service/network-layer policy, DNS behavior at runtime, and all possible process-level egress paths have not been independently attested. This remains a release blocker. Do not describe this candidate as guaranteeing that no outbound traffic can occur.

## Outbound-capable surface register

| Surface | Destination / data crossing | Current source-level controls | State |
|---|---|---|---|
| Librarian Connection Checker | Owner-approved official-source URLs; retrieved page bytes | Exact source manifest and host allowlist, HTTPS, DNS-pinned fetch, bounded redirects revalidated, quarantine and malware scan, rights review before indexing | Gate remains closed; no live acquisition performed |
| Legacy KJV and U.S. business seeders | Local corpus files only | Direct network imports/fetch functions removed; bounded local inputs; KJV pinned corpus fingerprint; business file basename/path containment | Offline-only |
| OpenAI model gateway | Prompt text and generated source sent to `api.openai.com` | Fixed endpoint, TLS verification, no environment proxy, redirects rejected, explicit provider-processing and cost approvals, `store=false`, only public-classified request content | Disabled unless owner configuration and per-request approvals are present; no real provider call in CI |
| Matrix knowledge used in model prompts | Retrieved knowledge excerpts | Matrix returns source license/review classification; Program Creation forwards only `public_domain` + `approved`; gateway independently rejects missing, internal, or unreviewed classifications | Internal excerpts stay local; public-domain approved excerpts are eligible only within an approved public request |
| Program artifact repair | Existing source file and repair brief | Artifact sensitivity is stored durably; legacy rows default to `unknown`; only stored `public` artifacts can be sent; non-empty repair direction needs separate public classification and provider/cost approvals | Unknown/internal/confidential/regulated repairs fail closed |
| Coordination-package handoff | Master/Clone coordination evidence and specialist notes | Package must itself be `public`, package export approval true, and request-level package export approval true, in addition to provider/cost approval | Internal packages blocked; no package sent during this work |
| FX reference-rate client | Currency pair codes only to `api.frankfurter.dev`; no member or account records | Fixed host/path, no proxy, TLS verification, redirects rejected, strict currency-code validation | Public reference lookup only when invoked; tests use a fake transport |
| Video Evolution worker | Minimal staged scene manifest to the separately configured worker | Separate exact approved-host setting, HTTPS only, no IP/local/internal targets, no proxy, TLS verification, redirects rejected, HMAC, explicit per-job export approval, synthetic/public data only, rights confirmation for each scene | No worker dispatch performed; requires explicit configuration and approval |
| SMTP / Greenmail adapter | Recipient, subject, message body | `SMTP_HOST` must exactly match `SMTP_ALLOWED_HOST`; STARTTLS; recipient-specific access grant, member send confirmation, and cost approval | Not configured; no email sent |
| Clone interface client | Bounded message and up to eight recent user/assistant turns to the dedicated Clone Render service | Fixed Clone hostname, fixed expected concierge/service identity, bearer token, TLS verification, no proxy, redirects rejected, no Master fallback | Cross-service transport to the designated Clone service; no live request performed |
| Clone MCP bridge | Read-only Clone status/operating logs and bounded Clone commands | Fixed Clone hostname/service identity, bearer token, fixed log-ID allowlist, bounded responses, TLS verification, no proxy, redirects rejected, no Master fallback | No live bridge call performed |
| Central federation | Messages to owner-registered company peers | Exact HTTPS host allowlists, DNS/public-address validation and pinned connector, no redirects, peer credentials, member-specific grants; Clone requires both `GREENCO_CLONE_FEDERATION_EGRESS_ENABLED=true` and `GREENCO_CLONE_INTERNAL_TEST_OWNER_APPROVED=true` | Clone federation egress remains off unless both owner gates are explicitly configured |
| Browser automation | Requests to approved websites; page text/screenshots | Owner host allowlist, member grant, owner/user approval, isolated driver required, driver must enforce a pre-request navigation/network guard | No isolated driver connected; execution fails closed |
| PostgreSQL backup/restore helper | `pg_dump` reads the configured Clone database and encrypted backup is written to the chosen local path; `pg_restore` writes only to a separately configured target | Clone service identity, DB isolation, exact source host/name/port, separate per-operation owner approval; restore target host/name/port must match owner configuration and be non-production; backup manifest attests Clone source; encrypted file mode 0600; child processes receive only PostgreSQL connection/TLS settings | No backup or restore performed |
| Render Sandbox runner | Generated source uploaded to Render control plane; guest execution | Separate `GREENCO_RENDER_SANDBOX_EXTERNAL_APPROVED=true`, explicit sandbox group, authenticated owner/per-run approval; guest network policy is deny-all and guest never receives Render API key | Disabled without the separate owner approval; no sandbox created or source uploaded |
| GitHub Actions CI | Repository source, test bundle and security-analysis artifacts within repository CI | CI uses disposable PostgreSQL; no live Render/Matrix database; tests mock external providers; artifacts are repository-scoped | CI provider receives source/build artifacts; no customer/member records are used or uploaded by these test jobs |

## Data classification rules now enforced

1. New program artifacts persist one of `public`, `internal`, `confidential`, `regulated`, or `unknown`.
2. Existing artifacts are migrated with `unknown`; they are never silently promoted to public.
3. External AI repair is allowed only for an artifact stored as `public`.
4. Matrix search retains `license_status` and `review_status`. Only approved public-domain excerpts are passed to the external model gateway.
5. Coordination evidence and repair directions have separate export classification/approval gates.
6. Provider transports reject redirects and do not inherit ambient proxy configuration.

## Verification boundary

The current exact-head CI evidence is recorded in the Clone execution register. It consists of static/regression tests, extracted portable-bundle smoke tests, disposable PostgreSQL acceptance, and CodeQL. Those checks do not prove Render runtime egress restrictions, DNS pinning at every service boundary, live ClamAV availability, production database identity, backup/restore isolation, or actual service-to-service isolation. Public sensitivity is a required caller/owner declaration, not an automated data-loss-prevention classifier; it does not independently detect personal or confidential content in arbitrary prompt text. Only explicitly approved public content should be submitted.

## Remaining release blockers

- Obtain an independently verifiable network-level egress policy for the Clone runtime, including explicit allowlist and deny-by-default behavior. Source-level checks are not a substitute.
- Verify the live Clone service identity, private database host/name, Matrix role separation, and backup/restore boundary without touching Master or production.
- Verify the live malware scanner and Connection Checker only after the owner-approved isolated gate is available.
- Verify the clean dependency install and live Clone/Matrix runtime in the isolated target.
- Keep generated-code execution at Gate 0 until the Clone-owned execution boundary is independently proven.
- Keep the PR open and unmerged; no Render deployment or live Matrix write is authorized by this document.
