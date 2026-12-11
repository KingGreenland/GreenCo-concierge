"""Clone-only, hash-pinned source-repair proposal staging.

This adapter lets the Coordinator turn a reviewed set of complete replacement files
into a durable, reviewable diff. It deliberately does not write files, run code,
commit to GitHub, or deploy. Those capabilities require a separately verified
isolated executor and repository-write boundary.
"""
from __future__ import annotations

import hashlib
import json
import os
from typing import Any


class RepairProposalError(ValueError):
    """Raised when a source-repair proposal is outside the Clone contract."""


def stage_source_repair_proposal(job: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(job, dict):
        raise RepairProposalError("A work-order object is required.")
    if os.environ.get("RENDER_SERVICE_ID", "").strip() != "srv-dc9j8jou01pc73a9sa10":
        raise RepairProposalError("Source-repair proposals are restricted to the registered Clone service.")
    if job.get("domain") != "software":
        raise RepairProposalError("Source-repair proposals must use the software domain.")

    payload = job.get("payload")
    if not isinstance(payload, dict) or payload.get("operation") != "stage_source_repair_proposal":
        raise RepairProposalError("Unsupported source-repair operation.")
    changes = payload.get("changes")
    if not isinstance(changes, list) or not changes:
        raise RepairProposalError("A non-empty complete-file change list is required.")

    agent_id = payload.get("ai_id", "greenco-fix-coding-ai")
    if not isinstance(agent_id, str) or not agent_id.strip():
        raise RepairProposalError("A valid Clone agent identifier is required.")

    # The workbench performs path normalization, secret screening, file-size limits,
    # and optimistic SHA-256 checks against the currently mounted Clone checkout.
    import greenco_program_workbench

    proposal = greenco_program_workbench.propose_changes(
        agent_id=agent_id.strip(),
        changes=changes,
    )
    diff = proposal.get("unified_diff")
    if not isinstance(diff, str) or not diff:
        raise RepairProposalError("The workbench did not produce a non-empty diff.")

    # Bind the evidence to the exact patch so later review can detect substitution.
    patch_sha256 = hashlib.sha256(diff.encode("utf-8")).hexdigest()
    work_order_id = str(job.get("work_order_id", "unassigned"))[:80]
    return {
        "verified": True,
        "completion_kind": "clone_source_repair_proposal_staged",
        "evidence_ref": "clone-repair-proposal:" + work_order_id,
        "proposal_id": proposal["proposal_id"],
        "proposal_status": "proposal_only",
        "patch_sha256": patch_sha256,
        "file_count": proposal["file_count"],
        "files": proposal["files"],
        "unified_diff": diff,
        "requires_owner_review": True,
        "requires_tests_before_acceptance": True,
        "source_written": False,
        "repository_mutated": False,
        "tests_run": False,
        "committed": False,
        "deployed": False,
        "execution_authorized": False,
        "authority_granted": False,
        "limitations": [
            "This work order stages a hash-pinned proposal only.",
            "No source files are changed by this adapter.",
            "No source code is executed or tested by this adapter.",
            "A separately approved and verified Clone-only executor is still required for apply, test, commit, and rollback.",
        ],
    }
