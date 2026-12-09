"""Clone-only durable queue for owner-reviewed program change proposals.

The adapter stores proposals as approval-blocked work orders. It never applies
patches, commits source, executes code, or starts a worker.
"""
from __future__ import annotations

import hashlib
import json
import re
import uuid

MAX_DURABLE_DIFF_BYTES = 48_000
MAX_DURABLE_PAYLOAD_BYTES = 60_000


class ProposalPersistenceError(ValueError):
    pass


def persist_proposal(proposal: dict, agent_id: str, *, store=None) -> dict:
    if not isinstance(proposal, dict) or proposal.get("status") != "proposal_only":
        raise ProposalPersistenceError("A valid proposal-only workbench result is required.")
    if not isinstance(agent_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,79}", agent_id):
        raise ProposalPersistenceError("A valid Clone agent attribution is required.")

    try:
        proposal_id = str(uuid.UUID(str(proposal.get("proposal_id"))))
    except (TypeError, ValueError, AttributeError):
        raise ProposalPersistenceError("Proposal ID must be a UUID.") from None

    diff = proposal.get("unified_diff")
    if not isinstance(diff, str) or not diff.strip():
        raise ProposalPersistenceError("A non-empty unified diff is required.")
    diff_bytes = diff.encode("utf-8")
    if len(diff_bytes) > MAX_DURABLE_DIFF_BYTES:
        return {
            "status": "blocked",
            "reason": "proposal_exceeds_durable_queue_payload_limit",
            "persisted": False,
            "source_mutated": False,
        }

    files = proposal.get("files")
    if not isinstance(files, list) or not files or len(files) > 20:
        raise ProposalPersistenceError("Proposal file metadata is invalid.")
    for row in files:
        if not isinstance(row, dict) or not isinstance(row.get("path"), str):
            raise ProposalPersistenceError("Proposal file metadata is invalid.")
        path = row["path"]
        if (not path or len(path) > 240 or path.startswith(("/", chr(92)))
                or any(part in {"", ".", ".."} for part in path.replace(chr(92), "/").split("/"))):
            raise ProposalPersistenceError("Proposal file path is unsafe.")
        for field in ("proposed_sha256",):
            if not isinstance(row.get(field), str) or not re.fullmatch(r"[0-9a-f]{64}", row[field]):
                raise ProposalPersistenceError("Proposal file hashes must be valid SHA-256 values.")
        base_hash = row.get("base_sha256")
        if base_hash is not None and (
            not isinstance(base_hash, str) or not re.fullmatch(r"[0-9a-f]{64}", base_hash)
        ):
            raise ProposalPersistenceError("Proposal base hashes must be valid SHA-256 values.")

    # The scope check and database gate happen before constructing or calling a store.
    from coordinator_work_orders import current_service_scope, PostgresWorkOrderStore
    if current_service_scope() != "clone":
        return {
            "status": "blocked",
            "reason": "exact_clone_service_scope_required",
            "persisted": False,
            "source_mutated": False,
        }
    import database
    if database.database_writes_enabled() is not True:
        return {
            "status": "blocked",
            "reason": "clone_database_write_gate_closed",
            "persisted": False,
            "source_mutated": False,
        }

    target_store = store if store is not None else PostgresWorkOrderStore()
    payload = {
        "operation": "review_program_change_proposal",
        "proposal_id": proposal_id,
        "requested_by_agent": agent_id,
        "file_count": len(files),
        "files": files,
        "unified_diff": diff,
        "diff_sha256": hashlib.sha256(diff_bytes).hexdigest(),
        "requires_owner_review": True,
        "requires_tests_before_acceptance": True,
        "source_mutation_allowed": False,
        "execution_allowed": False,
        "deployment_allowed": False,
    }
    try:
        encoded_payload_size = len(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8"))
    except (TypeError, ValueError):
        raise ProposalPersistenceError("Proposal payload is not JSON serializable.") from None
    if encoded_payload_size > MAX_DURABLE_PAYLOAD_BYTES:
        return {
            "status": "blocked",
            "reason": "proposal_exceeds_durable_queue_payload_limit",
            "persisted": False,
            "source_mutated": False,
        }

    result = target_store.enqueue({
        "idempotency_key": "program-change-proposal:" + proposal_id,
        "source": agent_id,
        "domain": "software",
        "objective": "Review Clone program change proposal " + proposal_id,
        "priority": 80,
        "required_capabilities": ["program_proposal_review"],
        "payload": payload,
        "service_scope": "clone",
        "requires_approval": True,
        "max_attempts": 1,
    })
    if not isinstance(result, dict) or not result.get("work_order_id"):
        raise ProposalPersistenceError("The durable proposal queue did not return a work-order reference.")
    return {
        "status": "persisted_pending_owner_approval" if result.get("status") == "blocked_approval" else "already_present",
        "persisted": True,
        "work_order_id": result["work_order_id"],
        "work_order_status": result.get("status"),
        "proposal_id": proposal_id,
        "diff_sha256": payload["diff_sha256"],
        "source_mutated": False,
        "execution_performed": False,
        "deployment_performed": False,
        "owner_approval_required": result.get("status") == "blocked_approval",
    }
