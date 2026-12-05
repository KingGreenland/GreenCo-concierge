"""Deterministic, no-external-side-effect worker for Master Concierge task stages.

Run only as a separately configured background worker after PostgreSQL storage
has been explicitly enabled. This worker performs bounded validation/staging;
it does not call an LLM, browse the web, send messages, spend money, or deploy.
"""
from __future__ import annotations

import argparse
import time

import master_concierge

COORDINATOR_ORDER = ("intake", "research", "safety", "synthesis")


def _review_stage(coordinator: str, stage: dict) -> dict:
    findings = stage.get("findings") or {}
    if coordinator == "intake":
        request = findings.get("request", "")
        return {"review_status": "accepted" if isinstance(request, str) and request.strip() else "needs_review"}
    if coordinator == "research":
        supplied = findings.get("supplied_evidence", [])
        return {
            "review_status": "staged",
            "evidence_count": len(supplied) if isinstance(supplied, list) else 0,
            "external_research_performed": False,
            "provider_required_for_fresh_research": True,
        }
    if coordinator == "safety":
        return {
            "review_status": "passed",
            "external_actions_authorized": False,
            "payment_or_purchase_authorized": False,
            "deployment_authorized": False,
        }
    if coordinator == "synthesis":
        return {
            "review_status": "prepared_for_master_review",
            "human_or_master_review_required": True,
            "autonomous_external_actions": False,
        }
    raise master_concierge.MasterOrchestrationError("Unknown coordinator stage.")


def process_one(worker_id: str = "master-coordinator-worker") -> bool:
    """Process at most one task's available stages. Return True when work was done."""
    worked = False
    for coordinator in COORDINATOR_ORDER:
        stage = master_concierge.claim_next_stage(coordinator, worker_id)
        if not stage:
            continue
        findings = _review_stage(coordinator, stage)
        if not master_concierge.complete_stage(stage["task_id"], coordinator, worker_id, findings):
            master_concierge.fail_stage(
                stage["task_id"], coordinator, worker_id,
                "Stage lease expired or could not be completed.",
            )
            continue
        worked = True
    return worked


def main():
    parser = argparse.ArgumentParser(description="GreenCo Master Concierge staged task worker")
    parser.add_argument("--once", action="store_true", help="Process one polling cycle and exit")
    parser.add_argument("--poll-seconds", type=int, default=5)
    args = parser.parse_args()
    if not 1 <= args.poll_seconds <= 60:
        parser.error("--poll-seconds must be between 1 and 60")
    while True:
        worked = process_one()
        if args.once:
            return
        if not worked:
            time.sleep(args.poll_seconds)


if __name__ == "__main__":
    main()
