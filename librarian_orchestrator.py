"""GreenCo AI Librarian: request planning, subject research intake and indexing orchestration.

The Librarian queues bounded work; it never treats retrieved material as instructions.
External source acquisition remains a separate, policy-gated adapter.
"""
from __future__ import annotations

import greenco_ai_logic_framework

import hashlib
import re
from typing import Any

import coordinator_work_orders
import greenco_knowledge_matrix as matrix
from greenco_ai_knowledge_draw_points import AGENT_DRAW_POINTS, get_agent_knowledge

MAX_SUBJECTS = 40
MAX_SUBJECT_CHARS = 240
MAX_OBJECTIVE_CHARS = 1800
LIBRARIAN_CAPABILITIES = ["knowledge_matrix_index", "knowledge_retrieval", "research_task_intake"]


class LibrarianRequestError(ValueError):
    """Invalid librarian request."""


def _clean(value: Any, field: str, limit: int) -> str:
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
        raise LibrarianRequestError(f"{field} must be non-empty text of at most {limit} characters.")
    return value.strip()


def normalize_subjects(subjects: list[str]) -> list[str]:
    if not isinstance(subjects, list) or not 1 <= len(subjects) <= MAX_SUBJECTS:
        raise LibrarianRequestError("subjects must contain between 1 and 40 entries.")
    output, seen = [], set()
    for item in subjects:
        subject = _clean(item, "subject", MAX_SUBJECT_CHARS)
        key = re.sub(r"\s+", " ", subject.casefold())
        if key not in seen:
            seen.add(key)
            output.append(subject)
    return output



@greenco_ai_logic_framework.with_operating_contract("greenco-librarian")
def submit_request(*, objective: str, subjects: list[str], requested_by: str = "master_concierge",
                   jurisdiction_code: str | None = None, priority: int = 60,
                   source: str = "master_concierge", idempotency_key: str | None = None,
                   requires_approval: bool = False) -> dict:
    """Queue a Librarian plan. Auto-execution is limited to approved local knowledge operations."""
    objective = _clean(objective, "objective", MAX_OBJECTIVE_CHARS)
    subjects = normalize_subjects(subjects)
    requested_by = _clean(requested_by, "requested_by", 160)
    if isinstance(priority, bool) or not isinstance(priority, int) or not 0 <= priority <= 100:
        raise LibrarianRequestError("priority must be an integer from 0 to 100.")
    if jurisdiction_code is not None:
        jurisdiction_code = _clean(jurisdiction_code, "jurisdiction_code", 32)
    if not isinstance(source, str) or source not in {"master_concierge", "specialist_module", "administrator"}:
        raise LibrarianRequestError("Unsupported Librarian request source.")
    allowed_jurisdictions = {code for code, _, _ in matrix.JURISDICTIONS} | {"US-PA"}
    if jurisdiction_code is not None and jurisdiction_code not in allowed_jurisdictions:
        raise LibrarianRequestError("Unsupported jurisdiction code.")
    stable_key = idempotency_key or "librarian:" + hashlib.sha256(
        (objective + "|" + "|".join(subjects) + "|" + str(jurisdiction_code)).encode("utf-8")
    ).hexdigest()
    return coordinator_work_orders.enqueue_work_order(
        source=source, domain="knowledge", objective="Librarian: plan, research-intake and index: " + objective[:430],
        priority=priority, idempotency_key=stable_key,
        required_capabilities=LIBRARIAN_CAPABILITIES,
        requires_approval=requires_approval,
        payload={
            "operation": "orchestrate_request", "objective": objective,
            "subjects": subjects, "requested_by": requested_by,
            "jurisdiction_code": jurisdiction_code, "priority": priority,
        },
    )


@greenco_ai_logic_framework.with_operating_contract("greenco-librarian")
def plan_request(payload: dict, *, work_order_id: str) -> dict:
    """Create idempotent subject research records and a follow-on approved-library index job."""
    if not isinstance(payload, dict) or payload.get("operation") != "orchestrate_request":
        raise LibrarianRequestError("Unsupported Librarian operation.")
    objective = _clean(payload.get("objective"), "objective", MAX_OBJECTIVE_CHARS)
    subjects = normalize_subjects(payload.get("subjects"))
    requested_by = _clean(payload.get("requested_by", "master_concierge"), "requested_by", 160)
    jurisdiction = payload.get("jurisdiction_code")
    priority = payload.get("priority", 60)
    if jurisdiction is not None:
        jurisdiction = _clean(jurisdiction, "jurisdiction_code", 32)
    if isinstance(priority, bool) or not isinstance(priority, int) or not 0 <= priority <= 100:
        raise LibrarianRequestError("priority must be an integer from 0 to 100.")

    matrix.ensure_schema()
    research = []
    for subject in subjects:
        query = f"{subject}: {objective}"
        item = matrix.create_or_get_research_task(
            query, jurisdiction_code=jurisdiction, requested_by=requested_by, priority=priority
        )
        research.append({"subject": subject, "task": item["task"], "created": item["created"]})

    index_order = coordinator_work_orders.enqueue_work_order(
        source="specialist_module",
        domain="knowledge",
        objective="Index all approved Librarian knowledge files for " + objective[:430],
        priority=priority,
        idempotency_key="librarian-index:" + work_order_id,
        required_capabilities=LIBRARIAN_CAPABILITIES,
        requires_approval=False,
        payload={"operation": "index_local_library", "trigger_work_order_id": work_order_id},
    )
    return {
        "verified": True, "completion_kind": "librarian_research_intake_and_index_scheduled",
        "objective": objective, "subjects_registered": len(research), "research_tasks": research,
        "index_work_order": index_order, "external_research": "queued_for_research_adapter_or_human_review",
        "evidence_ref": "librarian-plan:" + work_order_id,
    }


@greenco_ai_logic_framework.with_operating_contract("greenco-librarian")
def draw_for_task(ai_id: str, task: str, *, jurisdiction_code: str | None = None,
                  limit: int = 5, queue_gaps: bool = True) -> dict:
    """Draw relevant knowledge; if coverage is absent, create a Librarian request."""
    draw = get_agent_knowledge(ai_id, task, limit=limit, jurisdiction_code=jurisdiction_code)
    gap_request = None
    if queue_gaps and draw.get("result_count", 0) == 0:
        gap_request = submit_request(
            objective=task, subjects=AGENT_DRAW_POINTS[ai_id]["topics"],
            requested_by=ai_id, jurisdiction_code=jurisdiction_code,
            idempotency_key="draw-gap:" + hashlib.sha256((ai_id + "|" + task).encode()).hexdigest(),
        )
    return {**draw, "gap_request": gap_request,
            "knowledge_state": "drawn" if draw.get("result_count", 0) else "research_gap_queued" if gap_request else "not_found"}


@greenco_ai_logic_framework.with_operating_contract("greenco-librarian")
def complete_task_knowledge_check(ai_id: str, task: str, *, jurisdiction_code: str | None = None) -> dict:
    """Task-completion gate: report evidence coverage and enqueue missing-knowledge work."""
    draw = draw_for_task(ai_id, task, jurisdiction_code=jurisdiction_code, limit=5, queue_gaps=True)
    return {
        "knowledge_check_passed": draw.get("result_count", 0) > 0,
        "result_count": draw.get("result_count", 0), "retrieval_mode": draw.get("retrieval_mode"),
        "evidence": [{"title": x.get("title"), "source": x.get("source"),
                      "source_id": x.get("source_id"), "chunk_id": x.get("chunk_id")}
                     for x in draw.get("results", [])],
        "gap_request": draw.get("gap_request"),
        "note": "This is a knowledge coverage check, not proof that the business task itself is complete.",
    }


@greenco_ai_logic_framework.with_operating_contract("greenco-librarian")
def retrieve_agent_work_notes(ai_id: str, *, requested_by: str = "greenco-librarian",
                              limit: int = 50) -> dict:
    """Read bounded work-table metadata and notes through the Librarian boundary."""
    ai_id = _clean(ai_id, "ai_id", 80)
    requested_by = _clean(requested_by, "requested_by", 80)
    if requested_by not in {ai_id, "greenco-librarian", "greenco-master-concierge"}:
        raise LibrarianRequestError("Only the owning AI, Librarian, or Master Concierge may request this work-table view.")
    import greenco_agent_work_tables
    items = greenco_agent_work_tables.list_agent_work_items(ai_id, limit=limit)
    bounded = []
    for item in items:
        bounded.append({
            "source_work_order_id": item.get("source_work_order_id"),
            "domain": item.get("domain"),
            "objective": item.get("objective"),
            "priority": item.get("priority"),
            "status": item.get("status"),
            "attempts": item.get("attempts"),
            "result_summary": item.get("result_summary"),
            "evidence_ref": item.get("evidence_ref"),
            "error_code": item.get("error_code"),
            "notes": item.get("notes") or [],
            "updated_at": item.get("updated_at").isoformat()
                if hasattr(item.get("updated_at"), "isoformat") else str(item.get("updated_at") or ""),
        })
    return {
        "ai_id": ai_id,
        "requested_by": requested_by,
        "item_count": len(bounded),
        "work_items": bounded,
        "authority": "reference_only",
        "content_boundary": "Work-table metadata and agent-authored notes only; canonical task payloads remain in the authorized coordinator work-order store.",
    }


def build_worker_adapter():
    base = matrix.build_worker_adapter()

    def handle(job: dict) -> dict:
        payload = job.get("payload") or {}
        operation = payload.get("operation") if isinstance(payload, dict) else None
        if operation == "orchestrate_request":
            return plan_request(payload, work_order_id=job["work_order_id"])
        if operation == "completion_draw":
            ai_id = _clean(payload.get("ai_id", "greenco-master-concierge"), "ai_id", 120)
            task = _clean(payload.get("task"), "task", MAX_OBJECTIVE_CHARS)
            result = complete_task_knowledge_check(
                ai_id, task, jurisdiction_code=payload.get("jurisdiction_code")
            )
            return {
                "verified": True, "completion_kind": "task_knowledge_coverage_draw",
                "result": result, "evidence_ref": "librarian-draw:" + job["work_order_id"],
            }
        if operation == "read_agent_work_table":
            ai_id = _clean(payload.get("ai_id"), "ai_id", 80)
            requested_by = _clean(payload.get("requested_by", "greenco-librarian"), "requested_by", 80)
            result = retrieve_agent_work_notes(
                ai_id, requested_by=requested_by, limit=payload.get("limit", 50)
            )
            return {
                "verified": True, "completion_kind": "agent_work_table_read",
                "result": result, "evidence_ref": "agent-work-table:" + ai_id + ":" + job["work_order_id"],
            }
        return base(job)

    return handle


@greenco_ai_logic_framework.with_operating_contract("greenco-librarian")
def self_report():
    """Register this specialist with truthful capability and execution boundaries."""
    from greenco_ai_self_reporting import submit
    return submit(
        "greenco-librarian",
        operational_state="idle",
        evolution_state="evolving",
        implementation_state="partially_functional",
        current_location="librarian_orchestrator.py / loaded Concierge runtime",
        current_activity="Loaded; awaiting an approved knowledge assignment.",
        evolution_notes="Plans bounded subject research, checks knowledge coverage, and coordinates indexing of approved GreenCo reference material; arbitrary external source acquisition remains separately gated.",
        evidence="Module self-report during application startup",
        registration={
            "ai_id": "greenco-librarian",
            "name": "GreenCo AI Librarian",
            "role": "Knowledge research intake, coverage planning and approved-library indexing",
            "working_as": "Plans bounded subject research, checks knowledge coverage, and coordinates indexing of approved GreenCo reference material; arbitrary external source acquisition remains separately gated.",
            "domain": "knowledge",
            "version": "greenco-librarian/0.2.0",
            "module_ref": "librarian_orchestrator.py",
            "capabilities": ["research_task_intake","knowledge_matrix_index","knowledge_retrieval","knowledge_coverage_checks"],
        },
    )


try:
    self_report()
except Exception as _registration_error:
    print("GreenCo AI initial registration failed for greenco-librarian: %s" % type(_registration_error).__name__)
