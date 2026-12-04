# Member Identity, Licensing and Billing Attribution

## Identity and associations
- Each registration creates a private immutable UUID User ID and a separate Concierge ID.
- The server resolves the signed member session to the User ID. Browser-supplied IDs are never authorization.
- License records, permission grants, creation references, communication references, vendor sales and billing-attribution events are linked to the same member UUID.
- Public creator names, storefront identities and vendor account references remain separate from the private User ID.
- Identity audit events are recorded for sign-up, login, license changes, creation associations, communications and attributable transactions.

## Registration and default access
New registrations receive one baseline free license, `greenco.concierge.member`, with account/profile access, basic Concierge, private workspace read/write, basic business-matrix creation/read, Creator planning and artifact creation, secure communication send/read, license-read, billing-read and activity-read permissions. This supports the agreed no-up-front-fee creation model; attributable income is recorded for a later contractually authorized 5% settlement workflow. The baseline does not grant payment collection, payout, trading, admin, license-management, business-matrix administration, communication credential management or remote equipment-control authority. Elevated capabilities require a separate authorized license.

Additional licenses can only be assigned through a trusted server-side workflow. A grant requires an authorized actor, an approval reference, a versioned terms record and a signed-agreement reference before permissions become active. Product reference and expiry are retained. Suspension, expiry and revocation are also server-side actions and are audited.

## Owner license administration
- `GET /api/admin/members/{user_id}/commercial` returns one member's license and commercial ledger to an authenticated GreenCo owner.
- `POST /api/admin/members/{user_id}/licenses` assigns a license. The server records the authenticated owner email; the request must include an approval reference.
- `PUT /api/admin/members/{user_id}/licenses/{license_id}` changes a license to active, suspended, revoked or expired. The request must include an approval reference.
- Mutating routes require owner authentication and a same-origin request. They are not available to member sessions.

## Billing and attribution
The member commercial event ledger supports idempotent association of:
- user creations and program artifacts;
- secure Concierge communications;
- attributable sales and outside-vendor transactions;
- license references and commercial source records.

Amounts are recorded as integer minor currency units with a three-letter ISO currency code. The 5% commission preview is calculated only on the explicitly supplied eligible commission base. Tax, refunds, chargebacks and unrelated income must be excluded by the trusted transaction integration before an event is recorded. Duplicate idempotency keys do not create duplicate commercial events.

## Explicitly inactive
- Account deletion currently cascades through member commercial and identity records. Before any real sale, commission or payment data is recorded, GreenCo must implement a reviewed retention/anonymization workflow that preserves legally required transaction and audit records without retaining unnecessary personal profile data. No live payment or settled sales records are created by this staged implementation.
This implementation is an identity, entitlement and attribution foundation—not a payment processor. Payment collection, invoice settlement, connected-account onboarding, commission collection, refunds, chargebacks, vendor payouts and tax reporting remain disabled. No card is charged and no money moves. Provider webhooks and legal, tax, accounting and payment-provider review are required before activation. No live payment credentials or customer payment details belong in the member profile.

## Access and privacy
Member-facing commercial data is read-only and returned only for the signed-in member. License assignment and commercial event creation are trusted-server functions; no public API accepts a client-supplied member ID, license grant, transaction amount or billing state. Biometric verification remains local to a device passkey; GreenCo stores no face or fingerprint templates.

## Runtime setup and migration
The commercial module creates its PostgreSQL tables idempotently when a member registers or opens their profile. It depends on the existing `DATABASE_URL` and `member_accounts` table. Deploy only after the full test suite, migration review, tenant-isolation checks and security review pass. This branch is not a production release.


## Expiry reporting
- Member and owner license listings report an active entitlement as `expired` when its expiry timestamp has passed; permission checks already reject it at the database layer.

## Owner audit visibility
- The owner-only member commercial endpoint also returns the member's identity audit events (registration, sign-in, license changes, activity authorization/denial, passkey and communication associations).
- The owner dashboard renders these events alongside licenses and commercial attribution. Customer sessions cannot request another member's audit records.
