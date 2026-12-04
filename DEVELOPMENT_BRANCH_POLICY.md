# GreenCo shared development branch policy

## Purpose
`development` is the shared integration and staging branch for all GreenCo systems. It is the normal landing point for completed system work before any release review. It is not the production branch.

## Standard system workflow
1. Start each system task from the current `development` head.
2. Create one focused working branch named `system/<system-name>` (or `fix/<system-name>-<issue>` for a narrowly scoped repair).
3. Keep changes isolated to that system where practical. Do not copy stale branches forward or start parallel system work from unrelated feature branches.
4. Run that system's tests plus relevant shared-contract, security, and regression tests.
5. Open a pull request from the system branch back into `development`. Include changed files, test commands, exact workflow run links, known failures, data/security impact, and rollback instructions.
6. Merge only after checks pass and the change is reviewed. Then return to `development` for the next system task.
7. Delete or archive the completed system branch only after its merge and evidence are retained. Do not delete branches containing unmerged work.
8. Promote `development` to `main` only through a separate release review and explicit owner approval. No automatic production deployment or paid infrastructure change is authorized by this policy.

## Guardrails
- `main` remains the GitHub repository's production/default branch unless the owner separately changes that repository setting.
- `development` is the project-wide default starting point for new engineering work.
- No system may bypass tenant boundaries, authorization, audit logging, security checks, or rollback requirements.
- Never report simulated tests as live tests. Record exact commit SHA and workflow evidence.
- No purchases, paid services, live payments, trades, customer data operations, or production actions without the required explicit authorization.
- When a system branch is merged, its tested state returns to the shared `development` branch; unfinished work stays isolated on its system branch.

## Change feed
Append dated entries to the existing root `DEVELOPMENT_LOG.md` for every meaningful development change, test result, branch/PR transition, blocker, and rollback. Treat that file as the shared chronological feed; do not create a competing feed.
