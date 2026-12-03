# Proposed AI-Agent Payment Routing Policy — 2026-12-03

**Status: Proposed for human approval only.** No payment methods enabled and no live routing, accounts, credentials, funds, payouts, brokerage links or trades changed.

## Intent classification
Classify each request as SERVICE_PAYMENT, COMPANY_TREASURY, CUSTOMER_PROJECT_BUDGET, CUSTOMER_BROKERAGE_FUNDING, CRYPTO_MERCHANT_PAYMENT or CRYPTO_INVESTMENT_TRANSFER. Establish beneficial owner and purpose before routing. A customer payment to GreenCo is not a customer investment deposit.

## Routing
- **Service payments:** intended primary processor is Stripe after merchant approval. ACH debit (published 0.8%, $5 cap) is the low-cost processor route for eligible domestic invoices where customer authorization and delayed settlement are acceptable. Card/wallet for preference and conversion. Consider payer-initiated ACH credit/RTP/FedNow where supported, showing bank-specific fees.
- **Company treasury:** only GreenCo-owned verified accounts. Routine ACH push; urgent RTP/FedNow where both banks support; Fedwire for larger/time-critical transfers after dual approval and out-of-band beneficiary callback.
- **Customer project budget:** direct development fee is default. Optional income incubation remains customer-controlled. Customer funds their own same-name brokerage account directly. GreenCo records only independently settled contributions via an approved payment route. Never use customer trading capital or gains as GreenCo funds.
- **Crypto merchant payments:** disabled unless separately approved. If approved, use an authorized processor with screening and fiat settlement; disclose irreversibility/no-dispute/refund limitations. No self-custody default.
- **Crypto investment transfers:** not routed by Concierge. Customer uses own eligible broker/exchange/wallet. No GreenCo custody, exchange, transmission, trading or fee on investment capital/gains.

## Risk controls
Cards: fraud and chargeback monitoring, retain order/consent/delivery evidence. ACH debit: mandate, bank verification, returns and settlement holds. ACH credit/RTP/FedNow/wire: verified beneficiary and invoice reference; misdirected push payments may be unrecoverable. Crypto: confirm asset/network/amount/screening and settlement; no reversal/dispute assumed. Daily match invoice/order → provider transaction → payout → bank statement; exceptions go to human queue.

5% GreenCo product participation applies only to eligible completed product sales under signed terms. It never applies to brokerage deposits, customer capital, investment gains, loans, grants or unrelated service revenue. Contract must define fee base, tax, shipping, discounts, processor fees, FX, refunds and chargebacks.

## Prohibited without separate legal/provider approval
Customer fund custody, pooled balances, escrow, money transmission, wallet custody, crypto exchange, automatic brokerage debits, account aggregation, live investment advice/trading, split settlement, automatic payouts, changed beneficiaries or automated financial commitments.

## Human approval gates
Provider activation, bank account/rail changes, crypto enablement, fee or contract changes, payouts, refunds above policy limits, brokerage connections, custody/stored balances, marketplace split settlement, investment services.

## Revalidation
Before each release, agents recheck official pricing, eligibility, settlement, refund/return/dispute terms, bank support, jurisdiction and provider changes. Public pricing is indicative until confirmed in signed terms and account dashboard. See PAYMENT_RAIL_RESEARCH_2026-12-03.md for cost examples and sources.
