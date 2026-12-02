# GreenCo Platform Commission & Product Release Policy
**Version:** 2.0  
**Effective design date:** 2026-12-02  
**Status:** Approved operating design; not yet an active payment mandate or signed vendor contract.

## 1. Platform-wide 5% commission

GreenCo's planned platform commission is **5% of qualifying sales** made through the GreenCo marketplace/site or an approved outside-vendor sales channel that is connected to GreenCo and covered by an accepted written vendor agreement.

The rule applies to:
- products created, developed or supplied by GreenCo;
- products offered by independent or outside vendors through GreenCo listings;
- subscriptions, paid access, licenses or other monetization of a covered listing where the accepted agreement expressly includes that transaction type.

It does not apply to unrelated income, a vendor's general business revenue, employment or consulting income, personal transfers, investment returns, loans, gifts, donations unrelated to a covered listing, or sales made outside a GreenCo channel without an agreed and verifiable referral/attribution arrangement.

## 2. Calculation and adjustments

For a successfully captured/paid covered transaction:
- begin with the provider-confirmed transaction amount;
- exclude separately stated sales taxes collected for a government authority;
- subtract attributable refunds and final chargebacks;
- do not deduct payment-processing fees before calculating GreenCo's 5%;
- calculate 5% of the resulting non-negative qualifying amount;
- record the vendor's remaining 95% before separately disclosed processing, fulfilment, tax and other charges.

Use provider-confirmed currency precision and integer minor units. Refunds, reversals and final chargebacks create append-only adjustments. Pending, failed, merely authorized, duplicate or unverified transactions accrue no commission. The provider event must be authenticated, idempotent and mapped to the correct vendor, listing and agreement.

## 3. Vendor onboarding and consent

Before any listing is eligible:
1. verify the vendor's identity and authority to offer the product;
2. verify the listing and any relevant product rights;
3. identify the marketplace, merchant account, provider product/catalog and price references;
4. present the complete vendor agreement, including the 5% calculation, scope, attribution, reporting, refunds, disputes, settlement, term, termination and post-termination handling;
5. obtain and record the vendor's acceptance and effective date;
6. confirm the payment provider supports the intended marketplace or connected-account funds flow in the relevant jurisdictions;
7. obtain owner approval before enabling the relevant live payment capability.

No vendor is bound merely by a public website description or an unaccepted draft. Do not improvise custody or manual splitting of customer funds. Use an eligible, provider-supported marketplace/connected-account arrangement after legal, tax, accounting and provider review.

## 4. Independent security and intellectual-property review

Every new GreenCo-created product and every vendor product requiring GreenCo design, integration, modification or production work must have an IP/security clearance case before production or public release.

The case must record, as applicable:
- creator and rights-holder identity and chain of title;
- patent/prior-art search and dated source references;
- protection route selected with appropriate counsel (patent application, assignment, license, trade secret, copyright/design or documented no-patent route);
- evidence that the protection package was presented to the creator/rights holder;
- filing, acquisition or license evidence where that route is selected;
- jurisdiction and public-disclosure/confidentiality review;
- freedom-to-operate review and counsel evidence reference;
- implementation/registration checks and security review;
- independent reviewer result and source references;
- explicit creator/owner approval.

The release gate is **fail-closed**: missing, ambiguous, stale or blocked evidence means no production or public release. A patent application is not a granted patent. No AI reviewer may guarantee patentability, novelty or freedom to operate, or replace qualified patent counsel. A non-patent protection route may be used only when appropriately documented and approved.

## 5. Independent AI reviewer

The IP/security reviewer must run as a separate, least-privilege service from product-creation agents. It uses a separate authentication secret, receives only non-confidential case metadata and public-source references, records a traceable review result, and cannot edit its own controls, grant final owner approval, deploy a product or release the production gate by itself.

The reviewer is intended to alert, research and recommend. Authorized humans retain final authority. Its service is not considered active until a separately deployed worker, valid model credentials, bounded usage limits, health monitoring and end-to-end tests are verified.

## 6. Capital and activation safeguards

The initial GreenCo capital ceiling remains **$300**. No paid service, model/API usage, database upgrade, marketplace provider, vendor commitment, payment collection, payout or other spending may be activated without explicit owner approval. Prefer free tiers and test mode. All payment, vendor settlement and autonomous AI execution flags remain disabled until their own activation gates pass.

## 7. Current implementation truth

The website and application have product participation registration, product/provider review records, agreement evidence records, transaction-ledger foundations and an administrative IP clearance workflow. These are not equivalent to a live marketplace payment system.

As of this policy version, provider OAuth/onboarding, signed production webhooks, live commission collection/splitting, vendor payouts and the separate AI reviewer worker are not confirmed live. The IP reviewer source exists, but it must not be described as operational until its separate service is deployed and tested. The public website must continue to disclose these limitations accurately.

## 8. Production integration boundary

The administrative IP clearance registry and API are a workflow scaffold. They do not yet automatically block a manufacturing system, product publication pipeline or external vendor storefront. Until those integrations are built and end-to-end tested, the operating rule is that GreenCo personnel must not authorize production or public release without a recorded clearance case and human approval. Do not advertise automatic enforcement as active.
