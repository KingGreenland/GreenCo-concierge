# GreenCo Global — Global Sales & Distribution Network

**Status:** Target architecture and implementation specification. This document does not claim marketplace accounts, integrations, listings, advertising, payments or distribution operations are currently live.

## 1. Purpose

GreenCo's product lifecycle must include worldwide sales distribution, not stop at design, funding or manufacturing. For every approved product, the Concierge should identify suitable online marketplaces, regional commerce platforms, direct-sales channels, distributors and specialist retail channels; help the creator establish eligible seller presence; prepare localized listings and advertising; and coordinate approved order, fulfillment, support and sales reporting.

The objective is to maximize qualified market reach while protecting the creator's ownership, customer relationships, cash flow, reputation and control. "All platforms" means a continually researched catalogue of relevant, eligible channels—not a promise that every marketplace accepts every seller or product, or that one universal integration exists.

## 2. Creator-controlled marketplace onboarding

For each product/project, the AI prepares a marketplace opportunity list based on product category, target buyer, seller country, product restrictions, platform audience, fees, fulfillment requirements, returns, taxes, language, currency, shipping reach, API/integration availability and expected contribution margin.

Each platform card shows:
- platform, marketplace and target countries;
- product/category eligibility and prohibited/restricted-product checks;
- seller-country eligibility and business/individual account options;
- required identity, beneficial-owner, business, tax and payout verification;
- platform fees, commissions, advertising costs and payout timing where verified;
- listing, fulfillment, shipping, returns, customer-service and performance obligations;
- integration method and available permissions;
- source, date checked, confidence and unresolved requirements.

The creator selects the platforms and markets. The Concierge can prefill permitted application fields from information the creator has deliberately supplied and prepare the application, but the creator must review and submit it and complete identity, tax, bank/payout, beneficial-owner and other verification directly with the platform where required. Platform acceptance is not guaranteed.

Never fabricate identities, addresses, tax numbers, bank details, business registrations, reviews, sales history or eligibility. Never create duplicate or deceptive accounts, evade seller limits, bypass geographic restrictions or misrepresent who is the seller of record.

## 3. Credentials and authorization

The creator chooses account usernames and passwords directly on the marketplace's own secure registration page. GreenCo must not ask users to disclose marketplace passwords, one-time codes, recovery codes, full payment credentials or identity documents in ordinary chat or an unprotected form. Do not store or display passwords.

Where a marketplace offers an approved API or partner authorization flow, the creator connects the seller account through the platform's official OAuth/authorization screen and grants only the scopes required for the chosen services. Permissions must be least-privilege, revocable, logged, scoped to the creator's project/store and periodically reviewed. Tokens/secrets are encrypted in an approved secret store and never exposed to agents or logs. If a marketplace has no approved integration, provide a secure manual workflow and clearly label the work the creator must perform themselves.

The creator remains the seller/account holder unless a separate, explicit, legally reviewed merchant-of-record arrangement is agreed. Marketplace contracts and platform policies govern.

## 4. AI listing and advertising studio

For each approved product revision, the AI prepares channel-specific:
- titles, descriptions, bullet points, category and attributes;
- accurate specifications, dimensions, materials, compatibility and included items;
- original product photography/renders and permitted media;
- localized language, units, currencies and market-specific wording;
- search keywords, tags, product taxonomy and accessibility text;
- advertising copy, campaign concepts and audience hypotheses;
- pricing and promotion scenarios;
- shipping, delivery, warranty, returns and customer-support disclosures;
- compliance checks for claims, labeling, certifications, safety and restricted categories.

All factual claims must be traceable to approved product specifications, test evidence or customer-supplied verified information. No fabricated certifications, medical/environmental/performance claims, fake reviews, misleading scarcity or copied competitor content. AI-generated imagery must accurately represent the product and must not imply unverified features.

The AI can prepare drafts and recommendations. The creator or authorized seller approves the listing, claims, media, price, promotions, advertising spend, shipping promises and publication before they go live. Changes to a product revision or manufacturing specification trigger a listing consistency review.

## 5. Price model and GreenCo's product-specific 5% participation

For every product, the creator configures and accepts the applicable GreenCo participation terms before distribution. The agreed 5% product-specific participation must be visible in the product's pricing model and ledger. It applies only to the defined product/revenue base and term in the signed agreement—not unrelated creator revenue, investment assets, grants, loans or other products.

The pricing engine shows separately:
1. creator-entered base price or desired net proceeds;
2. GreenCo's agreed 5% participation and the precise calculation basis;
3. marketplace listing, transaction, payment, advertising and other platform fees;
4. manufacturing/unit cost and other approved product costs;
5. packaging, fulfillment, shipping, insurance, duties and taxes as applicable;
6. discounts, refunds, returns, chargebacks and reserve/holdback effects;
7. resulting customer-facing price, creator proceeds and project contribution margin.

The system must not assume that adding 5% to a base price automatically covers marketplace fees, taxes, shipping or manufacturing. It should calculate scenarios and show who bears each cost. The creator approves the final price and any price floor/ceiling, discount limits and promotion rules. No price or advertising spend changes outside the approved scope.

The 5% calculation basis must be explicit in the agreement (for example, eligible product sales revenue excluding specified taxes, shipping, refunds and chargebacks, if that is the agreed structure). Refunds, partial refunds, cancellations, chargebacks, discounts, currency conversion, marketplace-collected taxes and platform fees need defined treatment. Never silently change the basis.

## 6. Marketplace settlement and GreenCo billing

The marketplace's approved seller account and payout configuration determine where marketplace funds settle. GreenCo must not divert, intercept, split or withdraw marketplace payouts unless the platform, payment provider, contractual structure and applicable law explicitly authorize that flow.

Preferred initial approach: marketplace pays the creator's verified payout account; GreenCo records eligible completed sales and the agreed participation in a transparent product ledger, reconciles marketplace statements/fees/refunds, then issues a separate invoice or authorized payment request under the signed agreement. If a platform-supported split-settlement or connected-account product is later considered, it requires provider approval, legal review, clear disclosures, refund/chargeback handling, tax/accounting treatment, customer authorization, reconciliation and security controls before use.

AI may calculate, explain, reconcile and prepare invoices/payment requests. It cannot independently debit a seller account, change payout destinations, use customer credentials, pay itself from a marketplace balance, pay disputed charges or create unapproved commitments. No custody, stored balances, escrow or money transmission is implied.

## 7. Multichannel inventory, orders and fulfillment

A single approved product/SKU/revision record should map to channel-specific listings while keeping inventory and availability synchronized where integrations permit. Prevent overselling by accounting for:
- on-hand saleable stock by location;
- reserved stock and open orders across all channels;
- work in progress and confirmed inbound stock;
- quality holds, damaged/returned units and safety stock;
- channel-specific listing quantity and update latency;
- manufacturing lead time and verified replenishment capacity.

When an order arrives, capture channel/order ID, SKU/revision, quantity, price, discounts, taxes/fees, shipping promise, buyer destination (subject to privacy limits), payment/settlement status, fulfillment deadline and cancellation/return state. Coordinate pick/pack, shipping label, tracking, delivery, customer communication and support through approved providers and the creator's fulfillment plan.

Do not mark an order paid, shipped or delivered without source evidence. Do not accept an order if the product is prohibited, stock is unavailable, the delivery promise is unsupported or required compliance checks are incomplete. Exceptions route to the creator/Project Director.

## 8. Global channel discovery and expansion

The channel catalogue should be researched and maintained by country and product category. It may include general marketplaces (for example eBay and Temu where eligible), regional marketplaces, specialist platforms, social commerce, direct-to-consumer storefronts, wholesale/distributor networks and business-to-business procurement channels.

A platform's presence in a country does not prove seller eligibility, product eligibility, API access or profitable distribution there. Record official requirements and re-check them periodically. Rank opportunities by buyer fit, seller eligibility, expected reach, contribution margin, fees, fulfillment feasibility, returns burden, compliance, customer support, integration cost and operational risk—not audience size alone.

Creators may choose broad distribution or a limited channel pilot. AI can recommend, but must not automatically open accounts, publish listings, accept platform terms, start paid ads or enter new countries without the creator's authorization.

## 9. Customer privacy, IP and data boundaries

Each seller account and product workspace is tenant-isolated. The creator controls which product data, images, designs, commercial terms and sales information are shared with each platform, vendor, developer or service provider. Share only fields required for the approved purpose. Do not expose confidential CAD, manufacturing files, supplier quotes, customer lists or other IP to marketplaces unless necessary and authorized.

Use encryption in transit/at rest, access controls, scoped tokens, audit logs, retention/deletion policies, incident response and revocation. Comply with applicable privacy, consumer, advertising, tax, product safety, export and data-localization rules. Do not sell or repurpose customer/seller data for unrelated advertising or training without a separate lawful basis and explicit consent where required.

## 10. AI roles and approval boundaries

Specialist roles may include channel research, seller onboarding assistant, listing/content generation, translation/localization, pricing analyst, advertising planner, marketplace integration, inventory/order coordinator, customer support assistant, returns analyst, fee reconciliation and sales analytics.

AI can research, draft, calculate, classify, monitor, reconcile and recommend within authorized scope. Human/creator approval remains required for account registration/submission, contracts/terms, identity and tax attestations, payout setup, listing publication, price changes outside preset bounds, paid advertising, refunds/settlements where consequential, new market entry, data sharing and changes to seller-of-record status. Any future narrowly scoped automation requires explicit revocable authorization, defined limits, testing and auditability.

## 11. Performance and product evolution

The customer dashboard consolidates channel-level and total results while retaining source distinctions:
- impressions, clicks and conversion (where platform data supports);
- paid/accepted orders, cancellations, refunds and chargebacks;
- gross sales, discounts, platform fees, ad spend and net settlement;
- GreenCo participation accrual, invoiced, paid and disputed;
- units sold, inventory, stockouts and returns;
- shipping performance, delivery exceptions and customer issues;
- contribution margin by product, revision, channel and market;
- advertising results and attributable-sales limitations.

Do not treat views, clicks, likes, cart additions, waitlists or forecasts as sales. Compare channel performance over sufficient periods and sample sizes. AI recommends keep, optimize, expand, pause or withdraw a channel; creator approval is required for material changes. Sales results feed the existing 90-day keep-or-upgrade product review and sales-led manufacturing controls.

## 12. Implementation stages and launch gates

1. Publish channel-discovery catalogue and creator-facing comparison cards; no accounts or transactions.
2. Build product-specific channel selection, eligibility checklist and onboarding preparation.
3. Implement secure seller connection using official authorization/OAuth for the first approved marketplace; begin with eBay API research/integration, subject to developer approval and testing.
4. Build listing drafts, localized content and creator approval workflow.
5. Add channel-level pricing calculator and product-specific 5% ledger calculations.
6. Add order, inventory and settlement reconciliation in read-only/sandbox mode.
7. Add fulfillment and support coordination using approved integrations.
8. Add further marketplaces one at a time after official API/partner eligibility, terms, security and operational testing.
9. Pilot a single creator, one product and one marketplace before expanding channel count or automating any action.

Before live launch: review marketplace terms and API agreements; seller-of-record and agency status; business/tax registrations; sales tax/VAT/GST and marketplace-facilitator rules; consumer protection, advertising and product labeling; privacy and cross-border transfers; IP and licensing; payment services, money transmission/custody/split settlement; refunds, chargebacks and reserves; sanctions/export controls; product safety and restricted goods; insurance, accounting and jurisdiction-specific legal advice. Do not imply GreenCo is a broker, payment processor, merchant of record or authorized marketplace agent unless the structure and approvals actually establish that status.



## 14. Network-wide 5% transaction participation — internal and external sellers

### Universal network rule

The GreenCo commercial model applies the same **5% network participation fee** to every eligible completed product sale facilitated, originated, listed, referred, processed, fulfilled or managed through GreenCo, whether the product was created/manufactured inside GreenCo or supplied by an independent outside vendor. The fee is not limited to GreenCo-created products.

Covered participants may include GreenCo product creators, manufacturers, existing manufacturers joining the network, wholesalers, distributors and approved independent sellers. Covered transaction channels include GreenCo's own storefront/network and connected third-party marketplaces where a sale is attributable to a GreenCo listing, referral, campaign, integration, order workflow or fulfillment service.

A vendor's unrelated sale made entirely outside GreenCo, with no GreenCo listing, referral, lead, order, payment, fulfillment, advertising or other distribution service, is not automatically chargeable merely because the vendor has a GreenCo profile. Participation terms must define attribution and any post-referral attribution window before onboarding.

### Fee calculation and transaction events

Default calculation: **5% of the product sale subtotal actually collected for the eligible transaction, before deducting marketplace commissions, payment-processing fees, advertising costs, manufacturing costs or other seller expenses.** Separately itemized sales/VAT/GST taxes and separately itemized shipping charges are excluded from the fee base by default. Discounts reduce the sale subtotal before the fee is calculated. Cancellations and fully refunded sales incur no final fee; partial refunds, returns, chargebacks, fraud losses, currency conversion and disputed transactions are adjusted proportionately under the published seller agreement. If the business later proposes a different fee base, it must be disclosed and accepted before it takes effect; no retroactive change.

A sale becomes fee-eligible only when the order is valid and the relevant sale proceeds have actually settled/been collected, subject to the agreed refund/chargeback adjustment rules. Pending orders, unpaid invoices, abandoned carts, views, clicks, leads, waitlists, forecasts and uncollected amounts are not completed sales.

### Seller disclosure and agreement

Every internal creator and external vendor must accept clear participation terms before listing or selling through GreenCo. Terms disclose:
- the universal 5% fee and exact calculation basis;
- covered channels and transaction-attribution rules;
- when the fee accrues and when it is invoiced/collected;
- handling of discounts, taxes, shipping, refunds, returns, chargebacks, cancellations and currency conversion;
- marketplace and payment-provider fees, which are separate;
- statement, reconciliation, dispute, audit and record-retention processes;
- termination, delisting and treatment of orders/attributions created before termination.

The same base rate applies to internal and external eligible sales. Any exemption, promotional rate or negotiated variation requires an authorized written amendment and must be visible in the seller's account; AI cannot silently change rates.

### Collection and accounting

The default operating design is to record the fee in the seller's transaction ledger and reconcile it against marketplace statements or GreenCo order records. Where marketplace proceeds pay directly to the seller, GreenCo issues a transparent invoice or payment request under the accepted agreement. Automatic deduction, split settlement, marketplace payout diversion or direct debit is permitted only if the marketplace/payment provider supports it and the legal, tax, contractual, security and authorization requirements have been approved. GreenCo must not imply that it can collect from an external marketplace merely because a listing is present.

Each transaction record stores channel/order reference, seller, product/SKU/revision, gross product subtotal, discounts, excluded taxes/shipping, fee base, 5% calculation, currency/rate source, refund/chargeback adjustments, settlement evidence, invoice/payment status and audit events. Sellers can inspect and reconcile every fee. Disputed amounts are flagged and handled under the agreement; AI cannot debit an account or pay itself without an authorized provider flow.

### Legal and platform launch gate

Before launch, obtain jurisdiction-specific legal and tax review of marketplace agency/commission arrangements, seller-of-record status, commercial agent or intermediary rules, platform terms, payment services/money transmission/custody, tax invoicing, VAT/GST/sales-tax treatment, consumer disclosures, refunds/chargebacks, cross-border transactions and data protection. Each marketplace's API/partner terms must permit the intended listing, referral, order and fee workflow. If a platform prohibits the arrangement, do not route that channel through a workaround; present a compliant alternative or do not offer it.

This is the intended GreenCo commercial policy and target system behavior. It is not a claim that fee agreements have been signed, integrations are live, or fees are currently being collected.

## 15. Current implementation status

This is a target specification. The current GreenCo site has static product and vendor pages and previously documented planning workflows. It does not yet have a live marketplace catalogue, seller account creation, seller OAuth connections, marketplace API integrations, automated listings, advertising, unified inventory, order synchronization, settlement reconciliation, seller dashboard or automated 5% collection. Payment and AI runtime features remain disabled pending the previously defined legal, provider, security and owner-approval gates.
