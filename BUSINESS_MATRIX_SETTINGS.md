# Business Matrix Settings and Local Concierge Identity

## Purpose
Each participating company owns a separate Business Matrix and chooses the display name of its local Concierge. The member who creates a matrix is recorded as its initial owner. Company settings are tenant-scoped and only the company's owner or administrator may change them.

## Current beta behavior
- A signed-in member can create one or more business matrices.
- Each matrix stores its business name and local Concierge display name.
- Plant Automation is OFF by default and can be enabled only by a company owner or administrator.
- Enabling Plant Automation enables demand-opportunity matching/planning only. It does not accept an order, schedule production, purchase materials, dispatch equipment, access controllers, or write to a PLC.
- Human acceptance of opportunities and approval of material purchases remain required.
- Company membership and settings are stored in PostgreSQL; list/detail/update queries are scoped through the authenticated member's membership row.
- The creator of a company matrix becomes its owner. Additional user invitation and role-management workflows are not yet implemented.

## Federation boundary
This is the persistent local identity/settings layer, not a remote connector. The earlier federation envelope is still a contract only. Secure remote authentication, message signing, replay protection, durable handoff queues, external demand ingestion, billing integrations, and live plant interfaces remain unconnected.

## Operations safety
Plant Automation ON means "find and prepare relevant customer-demand opportunities." It never means "run the plant." Equipment profiles and technical documents remain owner-authorized references. Local safety systems and qualified human operators remain authoritative. No purchases, financial movements, machine dispatch, controller downloads, PLC writes, or safety-system access are implemented.

## Next implementation gates
1. Add invitations and revocable company roles with verified email and audit history.
2. Add a signed, mutually authenticated business-to-business connector and durable idempotent handoff queue.
3. Add real customer demand ingestion and quote/acceptance workflow.
4. Add read-only equipment/document connectors after owner authorization and security review.
5. Add billing only after provider setup, signed commercial terms, test-mode reconciliation and explicit GreenCo approval.
