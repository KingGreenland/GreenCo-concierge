# GreenCo Concierge Extension and Upgrade Framework

## Purpose

The Concierge is intended to grow by adding independently versioned capability modules rather than continually rewriting its core. This first implementation supplies a safe registry contract for that future work.

## Extension lifecycle

1. **Manifest:** a module declares a stable lowercase ID, semantic version, supported extension API version, description, capabilities, permissions and minimum dependency versions.
2. **Review:** an administrator reviews the source, dependency chain, data handling, threat model, tests and compatibility. A manifest is metadata, not executable code.
3. **Trusted handler registration:** application-owned code registers the handler for the exact extension ID and version. The registry never imports a module from a user-supplied path, downloads code, evaluates code or executes a package.
4. **Approval:** an administrator explicitly approves the exact registered extension version.
5. **Permission grant:** activation grants only permissions declared by the manifest. Sensitive permissions such as payments, trading, device control and plant control require their own separate authorization and must not be granted merely because an extension requests them.
6. **Enablement:** dependencies must already be enabled and meet their declared minimum versions.
7. **Operation:** the host invokes only an enabled handler and supplies a context object. The extension must enforce tenant ownership and validate every input at its own boundary.
8. **Upgrade or rollback:** disable the current version, register a strictly newer compatible version, register its trusted handler, re-review and re-approve. Rollback is a deliberate re-registration of a previously reviewed version through the same process; never silently downgrade or auto-enable.

## Compatibility contract

- Current extension API: `1.0`.
- Extension versions use MAJOR.MINOR.PATCH semantic version strings.
- An extension must match the host API version exactly. An API-major upgrade requires an explicit migration and test cycle.
- Extension IDs are stable and lowercase snake_case.
- Dependencies declare minimum versions and must be enabled before dependents.
- The registry rejects undeclared permissions, missing handlers, unapproved extensions, incompatible APIs, invalid versions and unavailable dependencies.
- The registry is in-memory in this stage. Durable database storage, signed packages, cryptographic provenance, administrator authentication integration, isolated execution, resource quotas, audit persistence, marketplace distribution and UI are future integration steps.

## Security boundaries

- **No arbitrary plugin execution:** user-uploaded or marketplace-supplied Python/JavaScript is never imported or executed by this registry.
- **Least privilege:** a module receives only explicitly granted permissions from its declared permission list.
- **Sensitive operations stay gated:** payment writes, investment trading, device control and plant control are not enabled by default. Existing human approvals, safety interlocks and legal controls remain in force.
- **Tenant isolation:** handlers must use tenant-scoped service interfaces; they must not accept a tenant ID from untrusted request data as proof of ownership.
- **No silent updates:** new versions are disabled and lose prior approval until reviewed again.
- **Fail closed:** missing handlers, dependency failures, incompatible API versions and missing permissions stop activation or invocation.

## Adding a new feature

Create a manifest for the feature, implement its handler in trusted application code, add focused unit and integration tests, register both with the host, and submit the change for review. The host must not activate it until an administrator approves the exact version and grants the minimum required permissions.

Suggested future module families include research providers, CAD adapters, media creation, document conversion, browser automation, device agents, business integrations, financial data connectors and industrial telemetry. Each adapter must be independently tested and remain unavailable until its provider credentials, licensing, privacy, safety and operational requirements are satisfied.

## Current implementation status

The versioned registry and unit tests are source-code foundations. They are not yet connected to the live Flask app, database, admin console, customer marketplace or Render deployment. There is no live third-party extension loader or self-updating code path. This is intentional: code updates must remain reviewable and owner-controlled.
