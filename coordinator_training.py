"""Supervised, disposable competency exercises for GreenCo specialist workers.

The first exercise trains the deterministic Fix Coding AI reviewer against a
known-flawed synthetic program. It does not execute the supplied program, modify
repository files, train model weights, or grant production authority.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

EXERCISE_ID = "fix_coding_ai_baseline_v1"
EXPECTED_FINDINGS = {
    "EMPTY_IMPLEMENTATION",
    "DYNAMIC_EVAL",
    "UNRESOLVED_MARKER",
    "PROJECT_MANIFEST_MISSING",
}
SYNTHETIC_SOURCE = (
    "def unfinished_task():\n"
    "    pass\n"
    "\n"
    "def unsafe_lookup(value):\n"
    "    return eval(value)\n"
    "\n"
    "# TODO: replace this training-only stub\n"
)


class TrainingError(ValueError):
    """A training assignment or competency report is invalid."""


def build_assignment(work_order_id: str) -> dict:
    try:
        normalized_id = str(uuid.UUID(str(work_order_id)))
    except (ValueError, TypeError, AttributeError):
        raise TrainingError("A valid work-order UUID is required.") from None
    return {
        "exercise_id": EXERCISE_ID,
        "work_order_id": normalized_id,
        "worker": "fix_coding_ai",
        "objective": "Identify every seeded defect in a disposable Python source sample.",
        "source": SYNTHETIC_SOURCE,
        "language": "python",
        "file_manifest": [],
        "expected_findings": sorted(EXPECTED_FINDINGS),
        "constraints": {
            "execute_source": False,
            "write_repository_files": False,
            "use_production_credentials": False,
            "deploy_or_publish": False,
            "synthetic_data_only": True,
        },
    }


def review_training_result(assignment: dict, review: dict) -> dict:
    """Master-side rubric: compare evidence to ground truth and identify failure owner."""
    if not isinstance(assignment, dict) or assignment.get("exercise_id") != EXERCISE_ID:
        raise TrainingError("Unsupported training assignment.")
    if not isinstance(review, dict) or not isinstance(review.get("findings"), list):
        raise TrainingError("The worker did not return a structured findings list.")
    observed = {
        item.get("code") for item in review["findings"]
        if isinstance(item, dict) and isinstance(item.get("code"), str)
    }
    expected = set(assignment["expected_findings"])
    missing = sorted(expected - observed)
    unexpected = sorted(observed - expected)
    passed = not missing and not unexpected and review.get("status") == "repair_recommended"
    return {
        "exercise_id": EXERCISE_ID,
        "work_order_id": assignment["work_order_id"],
        "reviewed_by": "clone_concierge_policy",
        "reviewed_at": datetime.now(timezone.utc).isoformat(),
        "worker": assignment["worker"],
        "status": "passed" if passed else "failed",
        "competency": "seeded_defect_detection",
        "expected_findings": sorted(expected),
        "observed_findings": sorted(observed),
        "missing_findings": missing,
        "unexpected_findings": unexpected,
        "failure_owner": None if passed else "worker_capability_or_test_contract",
        "authority_granted": False,
        "next_step": "advance_to_repair_exercise" if passed else "repeat_training_after_review",
        "limitations": [
            "This proves only deterministic static detection of the seeded patterns.",
            "It does not prove code repair, runtime correctness, secure execution, or independent AI reasoning.",
        ],
    }


def run_training_assignment(job: dict) -> dict:
    """Execute one allow-listed training exercise and return evidence to the Clone Concierge."""
    if not isinstance(job, dict) or not isinstance(job.get("payload"), dict):
        raise TrainingError("A structured training work order is required.")
    if job["payload"].get("exercise_id") != EXERCISE_ID:
        raise TrainingError("Unknown software training exercise.")
    assignment = build_assignment(job.get("work_order_id"))

    import fix_coding_ai
    review = fix_coding_ai.review_source({
        "title": "Disposable GreenCo worker training sample",
        "language": assignment["language"],
        "source": assignment["source"],
        "file_manifest": assignment["file_manifest"],
        "project_context": "Synthetic training fixture only. Do not execute or save.",
    })
    clone_review = review_training_result(assignment, review)
    return {
        "verified": clone_review["status"] == "passed",
        "evidence_ref": "synthetic-training:" + assignment["work_order_id"],
        "completion_kind": "supervised_worker_competency_exercise",
        "assignment": {
            "exercise_id": assignment["exercise_id"],
            "worker": assignment["worker"],
            "constraints": assignment["constraints"],
        },
        "worker_review": {
            "status": review["status"],
            "finding_codes": sorted({
                item["code"] for item in review["findings"]
                if isinstance(item, dict) and isinstance(item.get("code"), str)
            }),
        },
        "clone_review": clone_review,
    }


def seed_baseline_training_order() -> dict:
    """Idempotently stage the baseline exercise when the isolated test poller is enabled."""
    import coordinator_work_orders
    return coordinator_work_orders.enqueue_work_order(
        source="clone_concierge",
        domain="software",
        objective="Run supervised baseline competency training for Fix Coding AI.",
        priority=95,
        payload={"exercise_id": EXERCISE_ID, "training_only": True},
        required_capabilities=["supervised_training"],
        idempotency_key="greenco-training:fix-coding-ai-baseline:v1",
        requires_approval=False,
    )
