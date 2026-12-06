# Master Concierge Administrative Intelligence and Dispatch Specification

## Priority 1 — Evolution AI improves the Master Concierge first

Program Evolution AI now submits an idempotent, priority-98 Librarian curriculum at startup on the isolated development service. The curriculum covers federal and Pennsylvania business law, corporation governance, regulatory compliance, patent and other intellectual-property administration, licensing, contracts, procurement, employment, tax/accounting, privacy, cybersecurity, insurance, safety, permits, project management, evidence handling, and legal-research limitations. The research intake is tagged US-PA.

This creates Librarian research-task records and schedules approved local indexing. It does **not** mean external sources have already been downloaded or verified. External acquisition, source validation, indexing, and a coverage report must be completed and evidenced before the Concierge marks a subject researched or mastered.

## Master Concierge administrative problem-solving cycle

1. Intake the requested outcome, owner, jurisdiction, deadline, value, and constraints.
2. Decompose it into legal, regulatory, patent/IP, finance, technical, operational, and administrative questions as applicable.
3. Retrieve knowledge-matrix evidence. Record source authority, citation/URL or document ID, publication/effective date, jurisdiction, applicable rule, exceptions, confidence, and conflicting evidence.
4. Queue missing evidence before relying on unsupported assumptions.
5. Construct a solution plan with alternatives, dependencies, expected value, costs, risks, deliverables, acceptance criteria, and rollback/contingency.
6. Run legality, rights, privacy, security, safety, and organizational-authority checks independently. A conclusion that an action is lawful is not itself permission to take that action.
7. Split the plan into small, idempotent work orders in the persistent outgoing `concierge_work_orders` queue. Each order must include recipient AI, domain, objective, required capabilities, dependencies, evidence references, scope, risk classification, authorization basis, and completion criteria.
8. Administration AI claims only work within its registered capabilities, permissions, workload limits, and active availability. It records progress, evidence, blockers, and handoff results.
9. Master Concierge reconciles results, detects duplicates/conflicts, checks deliverables, and closes the parent task only when all required children pass acceptance.
10. Preserve audit history and resumable checkpoints through interruptions.

## Authorization and execution policy

- **Automatic:** read-only research, approved-library indexing, internal drafting, calculations, classification, and reversible internal work explicitly included in a configured delegation policy.
- **Approval required:** filing or submitting legal/patent documents; accepting or signing contracts; making representations to authorities or third parties; sending external messages; spending or purchasing; collecting or transferring money; changing access/security permissions; production deployments; deleting or materially changing records; and actions whose authority or consequences are uncertain.
- Legal permissibility, intellectual-property ownership, license rights, corporate authority, user consent, provider terms, and execution permission are separate checks.
- No inferred consent, blanket permission, authority escalation by an AI, or bypass of existing work-order approval gates.
- Patentability, freedom-to-operate, legal compliance, and enforceability are not certified by the Concierge. Material legal and patent decisions must be reviewed by qualified counsel or the appropriate licensed professional.

## Administration AI work table

The existing persistent `concierge_work_orders` table is the outgoing work table. The next implementation stage must register an Administration AI identity and a dedicated, capability-limited adapter. It must not claim assignments are executable until that adapter is implemented, tested, and its runtime presence is fresh. Work-order claims must retain the existing per-AI one-active-order rule until the recipient is explicitly marked `evolved`; Program Evolution AI remains exempt only for its own bounded work.

## Current implementation boundary

The current code change makes Program Evolution AI submit the Concierge-first administrative curriculum at startup on the isolated development service. Librarian intake is idempotent and priority 98. It creates research-task records and schedules approved local indexing. It does not itself download external law, create an Administration AI runtime, dispatch external administrative actions, or authorize filings, spending, or third-party communications. Those are later implementation and verification gates.
