# Quarterly Product Evolution and Business Incubation

Status: product operating specification; not yet an automated or customer-facing feature.

## Objective

GreenCo maintains a development and research track for every customer product. In addition to responding to customer requests, it periodically looks for evidence-backed opportunities to improve the product, create useful new examples, and incubate related business opportunities.

## Quarterly review cadence

Run a review every three months for each active product, measured from its activation or last completed quarterly review. A missed review is marked overdue; it is not silently skipped or backdated. Customers may request an earlier review at any time.

Each cycle should:
1. Reconfirm the product's purpose, approved requirements, constraints and current version.
2. Gather relevant new research, standards, technology developments, public market signals, customer-authorized usage/performance feedback, test results and known defects.
3. Compare findings against the current product and prior review.
4. Identify candidate improvements and explain the evidence and uncertainty.
5. Develop upgrade concepts or prototypes where authorized and within agreed resources.
6. Test candidates against the current approved baseline.
7. Prepare a customer-facing quarterly evolution report and optional upgrade offers.
8. Record the customer's accept, reject, defer or request-for-more-information decision.

## What may be offered

Offers should match the nature of the product and may include:
- Updated or upgraded design.
- Improved software/program or feature set.
- Performance, reliability, safety, accessibility or maintainability improvement.
- New materials, components, manufacturing or operating process.
- Alternative architecture or design.
- New research objective or experiment.
- New product example, demonstration or reusable template.
- A related service, product line or business-incubation concept.

A business-incubation proposal must identify the customer problem, target users, evidence of demand, competitive alternatives, technical feasibility, costs and dependencies, risks, regulatory considerations, potential revenue model and a low-cost validation experiment. Clearly distinguish researched evidence from assumptions. Never present an unvalidated concept as a proven market opportunity.

## Customer offer format

Every quarterly offer includes:
- Current product and version reviewed, and review date.
- Summary of newly gathered information and its sources.
- The opportunity and the specific customer need it addresses.
- Proposed change and comparison with the current version.
- Evidence, confidence and unresolved questions.
- Expected benefit and measurable acceptance criteria.
- Risks, compatibility impacts, effort, cost and timeline where known.
- Whether it is maintenance, an included improvement, or out-of-scope paid work requiring a separate agreement.
- Options to accept, reject, defer or request clarification.

Do not manufacture upgrade offers merely to meet the calendar. If no worthwhile improvement is supported, report that no material upgrade is recommended this quarter and explain what was checked.

## Research and data boundaries

Use lawful, reputable public information and customer-authorized product data. Respect licenses, privacy, confidentiality, terms of service and intellectual-property rights. Do not scrape restricted sources or expose another customer's private information. Cross-customer learning may use only appropriately aggregated/de-identified information after privacy and contractual review, or explicit opt-in where needed. Do not train or personalize one customer's product using another customer's confidential project content by default.

Track source, retrieval date, relevance, evidence quality, and whether a statement is measured, independently reported, inferred or speculative. Preserve citations and research notes with each recommendation.

## Approval and change control

The quarterly engine may research, compare, draft proposals and run non-destructive tests within approved scope and resource limits. It may not automatically:
- Change an accepted production design or deployed program.
- Change product requirements, ownership, licensing or commercial terms.
- Purchase resources, incur new charges or expand budgets.
- Publish, sell, contact customers/suppliers or make commitments.
- Release or deploy an upgrade.
- Use private data for a new purpose.

The customer must explicitly approve the selected upgrade and any scope, price, data-use or commercial terms before implementation. A new version is not the approved version until customer acceptance and required quality gates are recorded. Preserve rollback paths where feasible.

## Business incubation workflow

Promising adjacent opportunities may be opened as separate incubation records linked to the originating product, without being treated as automatically included in the original product agreement.

Stages:
1. Signal captured.
2. Problem and user need defined.
3. Evidence and competitor research.
4. Feasibility and risk assessment.
5. Prototype / minimum viable example.
6. User validation.
7. Business case and operating model.
8. Customer decision: pursue, revise, defer or close.

Each incubation record needs its own owner, scope, budget approval, intellectual-property/rights review, milestones and decision log. No spending, incorporation, marketing, sales or third-party commitments without explicit authorization.

## Scheduling and audit records

For each product store:
- `activated_at`, `last_reviewed_at`, `next_review_due_at`
- Review cycle ID, status, reviewer/agent identities and completion timestamp.
- Research sources and evidence notes.
- Baseline product/version and test results.
- Candidate upgrades, recommendation rationale and confidence.
- Customer decision and approval record.
- Linked incubation opportunity IDs.

Use an idempotent scheduler: one review-cycle record per product per due period. Retries must not create duplicate reviews or duplicate offers. Failed or blocked reviews remain visible with the reason and retry status. Customers can control notifications and pause quarterly reviews.

## Success measures

Measure useful outcomes, not offer volume:
- Percentage of reviews completed on schedule.
- Evidence quality and source traceability.
- Recommendations accepted, rejected and deferred.
- Improvement against defined product acceptance criteria.
- Defects/regressions introduced by upgrades.
- Customer satisfaction and opt-out rate.
- Incubation concepts validated, abandoned early or advanced with customer approval.
- Actual customer value versus estimated cost.

The system should prefer fewer high-quality recommendations over frequent speculative upsells.

## 90-day market-version lifecycle model

For suitable new-market products, fast-moving categories and experimental offerings, the quarterly review can also serve as a 90-day market-version lifecycle decision. This is a proposed model to apply selectively, not a mandatory expiry date or automatic redesign requirement for every product.

The cycle is:
- **Days 1–30 — Launch and observe:** establish baseline version, target segment, pricing hypotheses, initial sales/orders, customer feedback, returns, quality and production performance.
- **Days 31–60 — Analyze and experiment:** compare evidence with hypotheses, investigate competitors and technology, identify measured problems and prepare low-cost, approved experiments or redesign candidates.
- **Days 61–90 — Decide and prepare:** test approved changes, assess demand and unit economics, confirm supplier readiness and present a versioned next-cycle proposal.

At the cycle decision, the creator/customer may maintain the current version, fund a redesign, reposition it, test a new variant or market, extend incubation, pause production or discontinue the line. The Project Director recommends based on evidence; it does not spend, redesign, replace or retire the product automatically.

For new-market incubation, use capped approved pilot budgets, limited production or make-to-order where feasible, measurable learning objectives and clear stop conditions. Separate paid orders and repeat purchases from waitlists, clicks, surveys and speculative forecasts. Do not scale output based on attention alone.

A redesign may create a new revision or SKU. Review compatibility, validation, certifications, supplier/tooling changes, existing inventory, warranties, service/spares, customer orders and changeover costs. Do not mix product revisions without approval and traceability. A new version enters production only after required design, validation, funding, supplier and demand approvals.

A 90-day market version may be refreshed after a cycle, but the underlying product line can continue across many cycles. Stable products may remain unchanged; successful products may continue for years; unsuccessful products may be stopped earlier. The cadence is a structured opportunity to learn and decide, not forced obsolescence.
