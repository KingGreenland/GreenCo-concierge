# Game release, PS5 publishing and GreenCo revenue share

## Intended creator workflow

1. A creator submits a plain-language game brief, selects PS5 (and any other targets), and identifies the IP owner and intended publisher.
2. The Game Creator produces the design specification, modular source project, original/licensed asset plan, test plan and platform-specific technical requirements.
3. The code-generation worker writes the engine project and platform adapter in an isolated workspace. The adapter must be built from the platform holder's authorized SDK; a generic PC build is not a PS5 build.
4. GreenCo runs automated tests, dependency and malware scans, performance/compatibility tests, privacy/security checks, accessibility checks and an independent IP/asset-rights review.
5. GreenCo prepares the publisher's PlayStation Partner submission package. A qualified human/authorized publisher submits through PlayStation's partner systems.
6. Sony partner approval, developer agreement, authorized SDK/hardware access and PlayStation certification are mandatory PS5 release gates. GreenCo cannot bypass or impersonate Sony's review.
7. After GreenCo QA, IP review, creator authorization and platform certification all pass, an authorized human approves the marketplace listing.
8. The title is listed on GreenCo with platform, version, ratings, ownership, refund/support terms and a clear purchase/delivery route. A PS5 customer obtains the actual PS5 game through the authorized PlayStation Store route; GreenCo must not sell an uncertified PS5 package as installable console software.
9. Each completed sale is reconciled against the payment processor or platform publisher settlement. Refunds, chargebacks and taxes are reconciled before calculating the GreenCo share.
10. Creator statements show gross sales, taxes, refunds, store/payment fees, net settled receipts, GreenCo's 5% share and creator proceeds.

## PS5-specific requirements

PlayStation's current partner materials describe developer/publisher registration, a project plan, approval, and an executed Global Developer and Publisher Agreement before access to the development ecosystem. Approved partners can self-publish on PlayStation Store, subject to Sony's platform processes. The actual PS5 SDK, build tools, test hardware and certification process are not public open downloads. GreenCo's adapter must therefore remain disabled until GreenCo or the customer's authorized publisher has the relevant approval and licensed tools.

Official starting points:
- PlayStation Partners: https://partners.playstation.net/
- Sony's 2026 overview of the partner and title-submission journey: https://sonyinteractive.com/en/news/blog/showing-your-game-to-playstation/
- Unity's PS5 workflow overview (also describes partner approval and console access): https://unity.com/solutions/playstation

A successful GreenCo internal QA result is not Sony certification. Sony certification is not a guarantee of editorial promotion or sales.

## Marketplace model and 5% GreenCo share

The code preview calculates GreenCo's 5.00% share on confirmed settled receipts after sales tax, refunds and final chargebacks. Platform/store and payment-processing fees are disclosed separately and are **not deducted** from the commission base. Example:

- Gross sales: $10,000.00
- Sales tax: $700.00
- Refunds: $200.00
- Commissionable settled receipts: $9,100.00
- GreenCo share (5%): $455.00
- Creator amount before separately allocated platform/payment fees and other agreed contractual adjustments: $8,645.00
- Platform store fees (disclosed separately): $300.00
- Payment processing fees (disclosed separately): $100.00

The creator/vendor agreement must state who bears platform/payment fees, the reporting periods, attribution, refund/final-chargeback handling, tax treatment, reserves if any, currency precision and payment timing before any live sale. The calculation preview does not collect or transfer money.

### Critical external-store distinction

For a GreenCo-hosted direct sale (such as an eligible web/PC download), Stripe Connect or another approved marketplace payment system may collect the buyer payment and apply an application fee/split, subject to onboarding, compliance and provider approval.

For a PS5 sale completed in PlayStation Store, Sony/platform publisher settlement is the source of truth. GreenCo cannot automatically take 5% from Sony's store checkout merely because the game was created on GreenCo. The 5% can be collected only if:
- GreenCo is the approved publisher/payee and its publishing/creator agreements allocate the share; or
- the customer/publisher separately contracts to report and remit the agreed GreenCo share from platform settlement statements; or
- a platform-authorized integration or other lawful settlement arrangement is established.

The marketplace must never imply a direct GreenCo PS5 checkout or automatic Sony royalty split until such an arrangement is real and tested.

## Implemented now vs. still gated

Implemented in this feature branch:
- PS5 release checklist logic with explicit partner approval, agreement, SDK/hardware, native build and Sony certification gates.
- Common QA, security/privacy, IP/asset-rights, ratings/metadata, creator agreement and human-release gates.
- A 5% GreenCo commission preview using decimal-safe arithmetic and confirmed settlement input.
- Read-only APIs: `POST /api/games/release-check` and `POST /api/games/revenue-preview`.
- Status flags report release-check and commission-preview capability separately from live marketplace sales and collection.

Not implemented:
- Model-backed source-code generation, PS5 SDK adapter, native PS5 build, PlayStation partner account, test hardware, certification submission or Sony approval.
- Persistent release dossiers, evidence upload/verification, actual QA runners, IP counsel clearance, age-rating submissions or signed creator agreements.
- GreenCo product catalog, digital entitlements/download delivery, Stripe Connect onboarding, checkout, webhooks, seller payouts, Sony settlement ingestion or live commission ledger.

No real money is collected or paid by these preview functions. They are not a substitute for platform authorization, legal review, a signed creator contract or payment-provider integration.
