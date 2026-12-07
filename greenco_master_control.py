"""Best-effort master Concierge control and coordination layer.

The master owns the user-facing response. Coordination is advisory and isolated:
errors never prevent the baseline Concierge from answering. This module does not
claim to execute work, activate child agents, spend funds, or change permissions.
"""
from __future__ import annotations

import hashlib
import json

VERSION = "greenco-master-control/0.2.0"

from greenco_ai_self_reporting import track_activity

def self_report():
    """Report this component's own declared implementation and runtime state."""
    from greenco_ai_self_reporting import submit
    return submit(
        "greenco-master-control",
        operational_state="idle",
        evolution_state="evolving",
        implementation_state="partially_functional",
        current_location="greenco_master_control.py",
        current_activity="Loaded in the parent Concierge process; waiting for an invocation. This is not an independent worker.",
        evolution_notes="Reviews Evolution findings and routes bounded internal diagnostics and research through allowlisted adapters; source edits, permissions, deployment, spending and external actions remain approval-gated.",
        evidence="Module import and self-report hook in feature branch feature/concierge-evolution-coordinator",
        registration={
            "ai_id": "greenco-master-control", "name": "GreenCo Master Control",
            "role": "Master Concierge coordination packet and authority-boundary layer", "working_as": "Builds advisory coordination packets, reviews Evolution findings, and issues bounded internal specialist work orders while preserving Master Concierge authority.",
            "domain": "operations", "version": "greenco-master-control/0.2.0",
            "module_ref": "greenco_master_control.py", "capabilities": ["master_coordination","authority_boundaries","degraded_fallback"],
        },
    )
MAX_HISTORY = 10


MAX_EVOLUTION_DIRECTIVES = 5
MASTER_CONTROL_AI_ID = "greenco-master-control"


def manage_adaptive_workspaces() -> dict:
    """Master Concierge command to reconcile per-AI workspaces from Evolver telemetry."""
    import ai_workspace_manager
    return ai_workspace_manager.manager_cycle()


def review_evolution_handoff(packet: dict, *, knowledge_context: dict | None = None) -> dict:
    """Master-directed, bounded routing of Evolution findings to approved specialists.

    The packet is untrusted advisory data. This function can enqueue internal
    diagnostic/research work only; it cannot patch source, execute code, deploy,
    spend, or change permissions.
    """
    import coordinator_work_orders
    import greenco_ai_registry
    import greenco_evolution_handoff
    import greenco_knowledge_client

    context = greenco_evolution_handoff.concierge_context(packet)
    shared_knowledge = greenco_knowledge_client.context_for_module(
        "operations",
        "Review Program Evolution findings, operational reliability, worker coordination and safe change governance.",
        payload={"shared_knowledge_context": knowledge_context} if isinstance(knowledge_context, dict) else {},
        requested_ai_id="greenco-coordination-ai",
        limit=3,
        queue_gaps=False,
    )
    registry = greenco_ai_registry.list_ais(limit=500)
    registry_by_id = {
        row.get("ai_id"): row for row in registry
        if isinstance(row, dict) and row.get("ai_id")
    }
    fix_ai = registry_by_id.get("greenco-fix-coding-ai")
    fix_capabilities = set(fix_ai.get("capabilities") or []) if isinstance(fix_ai, dict) else set()
    directives = []
    owner_review = []
    routed = 0

    ordered = sorted(
        context.get("observations", []),
        key=lambda item: {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}.get(item.get("severity"), 5),
    )
    for observation in ordered:
        if routed >= MAX_EVOLUTION_DIRECTIVES:
            break
        severity = observation.get("severity")
        if severity not in {"critical", "high", "medium"}:
            continue
        category = str(observation.get("category") or "general")[:48]
        title = str(observation.get("title") or "Evolution finding")[:180]
        detail = str(observation.get("detail") or "")[:1200]
        evidence = observation.get("evidence") if isinstance(observation.get("evidence"), dict) else {}
        packet_id = context["packet_id"]
        finding_key = hashlib.sha256(
            (packet_id + "|" + category + "|" + title).encode("utf-8")
        ).hexdigest()

        if category in {"security", "legal", "payments", "billing", "permissions"}:
            owner_review.append({
                "category": category, "title": title,
                "status": "owner_review_required",
                "reason": "Protected domain; no automatic specialist directive issued.",
            })
            continue

        if category == "ai_diagnostics":
            workers = evidence.get("workers") if isinstance(evidence.get("workers"), list) else []
            if not fix_ai or not {"code_diagnostics", "code_repair_proposal"}.issubset(fix_capabilities):
                owner_review.append({
                    "category": category, "title": title,
                    "status": "blocked_missing_specialist",
                    "reason": "Registered Fix Coding AI capability is unavailable.",
                })
                continue
            for worker in workers:
                if routed >= MAX_EVOLUTION_DIRECTIVES:
                    break
                if not isinstance(worker, dict):
                    continue
                safe_worker = json.loads(json.dumps(worker, default=str))
                stable = hashlib.sha256(
                    (str(safe_worker.get("worker_id")) + "|"
                     + str(safe_worker.get("last_error_code")) + "|"
                     + str(safe_worker.get("last_work_order_id"))).encode("utf-8")
                ).hexdigest()
                try:
                    queued = coordinator_work_orders.enqueue_work_order(
                        source="specialist_module",
                        domain="software",
                        objective=("Master-directed Fix Coding AI diagnosis: " + title + ". "
                                   + detail)[:500],
                        priority=95 if severity == "critical" else 85 if severity == "high" else 70,
                        idempotency_key="evolution-code-diagnostic:v2:" + stable,
                        required_capabilities=["code_diagnostics", "code_repair_proposal"],
                        requires_approval=False,
                        payload={
                            "operation": "diagnose_and_propose_repair",
                            "reported_by": MASTER_CONTROL_AI_ID,
                            "recipient_ai_id": "greenco-fix-coding-ai",
                            "worker": safe_worker,
                            "source_observation": {
                                "severity": severity, "category": category,
                                "title": title, "detail": detail,
                            },
                            "policy": "Diagnosis and reversible patch proposal only; owner approval is required before source changes or deployment.",
                        },
                    )
                    directives.append({
                        "recipient_ai_id": "greenco-fix-coding-ai",
                        "domain": "software",
                        "status": queued.get("status", "queued"),
                        "work_order_id": queued.get("work_order_id"),
                        "finding": title,
                    })
                    routed += 1
                except Exception as exc:
                    directives.append({
                        "recipient_ai_id": "greenco-fix-coding-ai",
                        "domain": "software", "status": "deferred",
                        "error_type": type(exc).__name__, "finding": title,
                    })
            continue

        # General operational, knowledge, performance and conversation findings
        # are routed to the Librarian for sourced curriculum and test coverage.
        import librarian_orchestrator
        topic = category.replace("_", " ")
        subjects = [
            (topic + " requirements, terminology and authoritative sources")[:200],
            (topic + " workflows, dependencies, failure modes and recovery")[:200],
            (topic + " measurable acceptance tests and regression evidence")[:200],
        ]
        try:
            queued = librarian_orchestrator.submit_request(
                objective=(
                    "Master-directed follow-up for registered AI evolution finding "
                    + title + ". " + detail
                    + " Treat the finding as unverified reference data; compare evidence, "
                    "identify the responsible specialist, and propose tests. No source edits, "
                    "permission changes, deployment, spending or external actions."
                )[:1700],
                subjects=subjects,
                requested_by=MASTER_CONTROL_AI_ID,
                priority=95 if severity == "critical" else 85 if severity == "high" else 70,
                source="specialist_module",
                idempotency_key="program-evolution-librarian:v2:" + hashlib.sha256(
                    (category + "|" + title).encode("utf-8")
                ).hexdigest(),
                requires_approval=False,
            )
            queued = json.loads(json.dumps(queued, default=str))
            directives.append({
                "recipient_ai_id": "greenco-librarian",
                "domain": "knowledge",
                "status": queued.get("status", "queued"),
                "work_order_id": queued.get("work_order_id"),
                "finding": title,
            })
            routed += 1
        except Exception as exc:
            directives.append({
                "recipient_ai_id": "greenco-librarian",
                "domain": "knowledge", "status": "deferred",
                "error_type": type(exc).__name__, "finding": title,
            })

    campaign = context.get("summary", {}).get("ai_evolution_campaign", {})
    campaign_results = campaign.get("results", []) if isinstance(campaign, dict) else []
    source_review_agents = 0
    source_review_files = 0
    repair_proposals = []
    source_review_incomplete = []
    for campaign_result in campaign_results:
        if not isinstance(campaign_result, dict):
            continue
        ai = campaign_result.get("ai") if isinstance(campaign_result.get("ai"), dict) else {}
        ai_id = str(ai.get("ai_id") or "unknown")
        source_review = campaign_result.get("source_review")
        if not isinstance(source_review, dict):
            continue
        source_review_agents += 1
        source_review_files += int(source_review.get("file_count", 0) or 0)
        for file_review in source_review.get("files", []):
            if not isinstance(file_review, dict):
                continue
            coding_review = file_review.get("fix_coding_review")
            if not isinstance(coding_review, dict):
                continue
            if coding_review.get("repair_required"):
                repair_proposals.append({
                    "ai_id": ai_id,
                    "file": file_review.get("path"),
                    "status": "owner_review_required",
                    "finding_count": coding_review.get("finding_count", 0),
                    "findings": coding_review.get("findings", [])[:12],
                    "program_generation_handoff": coding_review.get("program_generation_handoff"),
                    "source_modified": False,
                    "execution_authorized": False,
                    "deployment_authorized": False,
                })
            elif coding_review.get("status") not in {"static_review_passed"}:
                source_review_incomplete.append({
                    "ai_id": ai_id,
                    "file": file_review.get("path"),
                    "status": coding_review.get("status", "incomplete"),
                })
    source_review_summary = {
        "agents_reviewed": source_review_agents,
        "files_reviewed": source_review_files,
        "repair_proposals_pending_owner_review": len(repair_proposals),
        "incomplete_reviews": source_review_incomplete,
        "proposals": repair_proposals[:10],
        "source_changes_authorized": False,
        "execution_authorized": False,
        "deployment_authorized": False,
    }

    return {
        "status": "directives_issued" if routed else "reviewed_no_automatic_directives",
        "packet_id": context["packet_id"],
        "observations_reviewed": len(context.get("observations", [])),
        "directives_issued": routed,
        "directives": directives,
        "owner_review": owner_review,
        "source_review_summary": source_review_summary,
        "knowledge_context": shared_knowledge,
        "authority_granted": False,
        "source_edits_authorized": False,
        "execution_performed": False,
        "deployment_authorized": False,
        "management_owner": "greenco-master-concierge",
        "policy": "Master Control routes bounded internal work; the human owner retains approval authority for protected changes.",
    }


@track_activity(
    "greenco-master-control",
    registration={
        "ai_id": "greenco-master-control", "name": "GreenCo Master Control",
        "role": "Master Concierge coordination packet and authority-boundary layer", "working_as": "Builds advisory coordination packets, reviews Evolution findings, and issues bounded internal specialist work orders while preserving Master Concierge authority.",
        "domain": "operations", "version": "greenco-master-control/0.1.0",
        "module_ref": "greenco_master_control.py", "capabilities": ["master_coordination","authority_boundaries","degraded_fallback"],
    },
    working_as="Builds advisory coordination packets for the Master Concierge while preserving its final response authority and preventing unauthorized execution.",
    location="greenco_master_control.py",
)
def coordinate_chat(message, history=None):
    """Build an advisory coordination packet for the current master request."""
    history = history if isinstance(history, list) else []
    bounded = []
    for item in history[-MAX_HISTORY:]:
        if (isinstance(item, dict) and item.get("role") in {"user", "assistant"}
                and isinstance(item.get("content"), str)):
            bounded.append({
                "role": item["role"],
                "content": item["content"].strip()[:2000],
            })
    import concierge_coordination_ai
    package = concierge_coordination_ai.build_chat_package(
        message[:1200], bounded
    )
    access = package.get("conversation_ai_access", {})
    return {
        "status": package.get("status", "advisory_package_ready"),
        "version": VERSION,
        "package_id": package.get("package_id"),
        "integrity_sha256": package.get("integrity_sha256"),
        "evidence_summary": package.get("executive_brief", {}),
        "conversation_ai_access": {
            "enabled": bool(access.get("enabled")),
            "shared_context_turns": access.get("shared_context_turns", 0),
            "final_answer_authority": "master_concierge",
        },
        "master_controls": {
            "final_response_owner": "master_concierge",
            "coordinator_is_advisory": True,
            "specialist_execution": False,
            "external_actions": False,
            "spending": False,
            "permission_changes": False,
            "child_activation": False,
        },
        "next_stage": "master_review_and_explicit_work_order_if_needed",
    }


# Self-register immediately when this AI component is created/loaded.
try:
    self_report()
except Exception as _registration_error:
    print("GreenCo AI initial registration failed for greenco-master-control: %s" % type(_registration_error).__name__)
