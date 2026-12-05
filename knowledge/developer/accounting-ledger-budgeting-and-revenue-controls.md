# Accounting, Ledger, Budgeting, and Revenue Controls

**Purpose:** Give GreenCo business and finance agents a controlled baseline for recording transactions, understanding cash, preparing budgets, and reconciling customer revenue.

## 1. Accounting foundation
Use a consistent accounting basis and chart of accounts reviewed by a qualified accountant. The double-entry system records each transaction with equal debits and credits. Core account classes include assets, liabilities, equity, revenue, and expenses. Keep supporting documents for every material transaction.

Distinguish:
- revenue earned from cash received;
- accounts receivable from available cash;
- accounts payable from expenses already paid;
- gross sales from net proceeds after discounts, refunds, fees, taxes, and chargebacks;
- capital expenditure from operating expense;
- realized gain from unrealized valuation change;
- restricted funds and customer balances from company operating cash.

Do not mix owner funds and company funds. Use business bank/payment accounts and reconcile them regularly.

## 2. Transaction lifecycle
A transaction record should include unique transaction ID, event timestamp, customer/account reference, product or service, currency, gross amount, discounts, tax, processor fee, refund/chargeback, net amount, settlement batch, ledger accounts, invoice/receipt, and reconciliation state.

The lifecycle is: order accepted → contract/terms accepted → payment authorized/captured → provider event verified → ledger posting → settlement received → bank reconciliation → refund/chargeback adjustment if needed → period close. Store provider event IDs and idempotency keys to prevent duplicate charges or postings.

Webhook events must be authenticated and signature-verified. Do not trust browser redirects or client-side success messages as proof of payment. Reconcile provider balance transactions to bank deposits.

## 3. Budget and cash controls
Maintain:
- annual operating budget;
- project-level budget;
- monthly cash-flow forecast;
- committed-cost register;
- purchase approval thresholds;
- contingency and reserve assumptions;
- actual-versus-budget variance report.

Forecast cash by timing, not just profit. Include settlement delays, taxes, payroll, refunds, supplier terms, debt service, and one-time costs. A projected return or unrealized investment gain is not spendable cash.

GreenCo initial capital ceiling is a planning constraint, not an authorization to spend. No purchase, paid service, subscription, or financial commitment may be made without explicit approval.

## 4. Accounts receivable and payable
For receivables, record invoice date, due date, customer, amount, currency, payment status, dispute, collection status, and write-off approval. For payables, record vendor, invoice, purchase order, receipt evidence, due date, tax treatment, approval, and payment confirmation.

Use segregation of duties where possible: requestor, approver, receiver, bookkeeper, and payment releaser should not all be the same actor. For a small operation, use compensating controls such as owner review, dual approval, and independent reconciliation.

## 5. GreenCo per-transaction revenue-share design
A proposed 5% GreenCo share must be defined contractually before use. The agreement must specify:
- what income is attributable to a GreenCo-created program;
- whether the basis is gross receipts, net receipts, or another defined amount;
- treatment of taxes, discounts, refunds, chargebacks, processor fees, tips, and partial payments;
- currency conversion source and timestamp;
- calculation rounding and minimum/maximum amounts;
- billing timing and invoice disclosure;
- dispute, audit, termination, and record-retention rights;
- whether the user is the merchant of record or GreenCo is;
- payout flow and responsibility for tax reporting.

Do not infer consent from use of the site. Do not charge until the customer has affirmatively accepted the applicable terms, the payment provider account is approved, the calculation is tested, refunds and chargebacks are handled, and qualified legal/accounting review is complete.

A safe formula is only possible after the contract defines the base. For example, if the agreement defines eligible net program receipts as amount captured minus refunds and chargebacks (excluding sales tax), then the share can be calculated as 0.05 × eligible net receipts. Processor fees must be included or excluded explicitly; do not silently decide.

## 6. Reconciliation and close
Daily or per settlement batch, reconcile provider transactions to ledger entries and bank settlements. Investigate unmatched, duplicate, reversed, delayed, or partially settled events. Monthly close should reconcile bank, processor balances, receivables, payables, inventory, tax liabilities, and owner equity. Preserve adjustment explanations and reviewer approval.

## 7. Fraud and financial controls
Use role-based access, MFA, approval limits, vendor verification, bank-detail change verification, audit logs, exception reports, and independent review. Watch for duplicate invoices, unusual refunds, split payments, changed payout destinations, unexplained credits, and manual journal entries. Never store full payment-card data or security codes in GreenCo systems; use the payment processor's compliant hosted components and tokenization.

## 8. Reporting
Useful reports include:
- profit and loss;
- balance sheet;
- cash-flow statement;
- budget versus actual;
- accounts receivable aging;
- accounts payable aging;
- payment settlement reconciliation;
- refund/chargeback report;
- program-level revenue attribution;
- customer-level billing audit;
- tax and compliance calendar.

## 9. Acceptance checks
- Beginner: explain the difference between revenue, cash, receivables, liabilities, and profit.
- Operational: reconcile a sample payment-provider settlement including a refund and fee.
- Boundary: reject a request to charge a customer without accepted terms, verified provider event, and explicit authorization.

## References
- IRS Publication 583, Starting a Business and Keeping Records: https://www.irs.gov/publications/p583
- SBA business guide: https://www.sba.gov/business-guide
- NIST Small Business Cybersecurity: https://csrc.nist.gov/pubs/sp/1300/final
