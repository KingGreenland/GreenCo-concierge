# GreenCo Concierge — Engineering Guardrails

These safeguards apply to every future development session.

## 1. Recovery checkpoints
- Before a risky change, identify the last known-good commit and record it in DEVELOPMENT_LOG.md.
- A recovery branch is a pointer to a preserved commit, not a substitute for the commit history.
- Do not rewrite or force-push the primary branch.
- Prefer small, reversible commits. Avoid bundling unrelated changes.
- Keep the previous implementation available until the replacement passes tests.

## 2. Change control
Every meaningful change must record:
- reason and intended behavior;
- files and components affected;
- baseline commit;
- tests added/run and their results;
- deployment ID and status, if deployed;
- known limitations and rollback target.

For risky changes, implement on a feature branch first. Review the diff and test results before merging to main. Do not claim success based only on a successful commit or build.

## 3. Automated quality gate
- Run `python -m unittest discover -s tests -v` before considering a code change ready.
- GitHub Actions runs the same regression suite for pushes and pull requests to `main`.
- A failed or missing CI run means the change is not verified.
- Add regression coverage for every bug fixed and every new endpoint or behavior.
- Do not remove or weaken a test merely to make a build pass; document the reason and replace the coverage.

## 4. Deployment verification
- A GitHub commit is not proof of deployment.
- Check Render deployment history and confirm the deployment references the intended commit and reaches `live`.
- Verify the live homepage, `/health`, and `/api/status` after each application release.
- Record actual test results. If the available environment cannot reach the service, mark external verification blocked/unverified.
- Roll back if a deployment fails, causes a regression, or exposes unsafe behavior.

## 5. Security and data protection
- The current service is public and has no authentication or persistent application data store.
- Never place secrets, credentials, private keys, personal data, investor records, or confidential research in public dashboard content or source files.
- Secrets must be stored in a managed secret/environment-variable facility, never committed to Git.
- Before enabling write operations or storing user information, implement authentication, authorization, input validation, abuse controls, and durable storage.
- Treat all external inputs and AI-generated content as untrusted until validated.
- Require explicit human approval for spending, contracts, external commitments, irreversible actions, and consequential decisions.
- Do not provision paid resources or incur charges without explicit user approval.

## 6. Rollback procedure
1. Stop further changes and identify the last known-good commit in DEVELOPMENT_LOG.md.
2. Inspect the target commit and the changes being reversed.
3. Restore the affected files from the known-good commit, or create a revert commit for the unwanted commit(s). Preserve history; do not force-push.
4. Run the full regression suite.
5. Commit the rollback with a clear message referencing the change being reversed.
6. Confirm the new Render deployment reaches `live` and verify live endpoints.
7. Append a rollback entry to DEVELOPMENT_LOG.md, including cause, restored commit, rollback commit, tests, and deployment status.

Useful Git commands for a local checkout:
```bash
# Inspect history
git log --oneline --decorate -15

# Inspect a change before reversing it
git show --stat <commit>
git diff <known-good-commit>..<current-commit>

# Safely create a rollback commit (does not rewrite history)
git revert <unwanted-commit>

# Restore a particular file from a known-good commit, then commit the restoration
git checkout <known-good-commit> -- path/to/file
git add path/to/file
git commit -m "Restore path/to/file to known-good version"
```

For multiple dependent commits, review the range carefully and revert in reverse dependency order. Do not blindly reset the shared primary branch.

## 7. Session-start checklist
1. Read DEVELOPMENT_LOG.md and this file.
2. Inspect the current source and latest commits.
3. Check GitHub Actions status and Render deployment status.
4. Identify the latest known-good checkpoint.
5. Resume the first unfinished task; do not assume an earlier deployment is still current.

## 8. Session-end checklist
1. Ensure every code change is committed and pushed.
2. Record commit IDs, CI results, deployment IDs/status, and verification limits.
3. Update the implementation inventory and next steps.
4. State clearly what is working, what is not implemented, and what remains unverified.
