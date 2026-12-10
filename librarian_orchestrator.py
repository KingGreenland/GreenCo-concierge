"""GreenCo AI Librarian: request planning, subject research intake and indexing orchestration.

The Librarian queues bounded work; it never treats retrieved material as instructions.
External source acquisition remains a separate, policy-gated adapter.
"""
from __future__ import annotations

import hashlib
import re
from typing import Any

import coordinator_work_orders
import greenco_knowledge_matrix as matrix
from greenco_ai_knowledge_draw_points import AGENT_DRAW_POINTS, get_agent_knowledge

MAX_SUBJECTS = 40
MAX_SUBJECT_CHARS = 240
MAX_OBJECTIVE_CHARS = 1800
LIBRARIAN_CAPABILITIES = ["filing_catalog_index", "filing_search_retrieval", "filing_request_intake", "connection_checker_control", "bounded_external_research", "knowledge_section_management", "knowledge_source_provenance", "knowledge_duplicate_review", "knowledge_agent_access", "matrix_archive_storage", "matrix_archive_retrieval", "matrix_storage_metrics", "customer_asset_rights_lookup", "knowledge_retention_preview"]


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


def submit_request(*, objective: str, subjects: list[str], requested_by: str = "clone_concierge",
                   jurisdiction_code: str | None = None, priority: int = 60,
                   source: str = "clone_concierge", idempotency_key: str | None = None,
                   requires_approval: bool = False) -> dict:
    """Queue a Librarian plan. Auto-execution is limited to approved local knowledge operations."""
    matrix.require_clone_owner()
    objective = _clean(objective, "objective", MAX_OBJECTIVE_CHARS)
    subjects = normalize_subjects(subjects)
    requested_by = _clean(requested_by, "requested_by", 160)
    if isinstance(priority, bool) or not isinstance(priority, int) or not 0 <= priority <= 100:
        raise LibrarianRequestError("priority must be an integer from 0 to 100.")
    if jurisdiction_code is not None:
        jurisdiction_code = _clean(jurisdiction_code, "jurisdiction_code", 32)
    if not isinstance(source, str) or source not in {"clone_concierge", "specialist_module", "administrator"}:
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


def plan_request(payload: dict, *, work_order_id: str) -> dict:
    """Create idempotent subject research records and a follow-on approved-library index job."""
    matrix.require_clone_owner()
    if not isinstance(payload, dict) or payload.get("operation") != "orchestrate_request":
        raise LibrarianRequestError("Unsupported Librarian operation.")
    objective = _clean(payload.get("objective"), "objective", MAX_OBJECTIVE_CHARS)
    subjects = normalize_subjects(payload.get("subjects"))
    requested_by = _clean(payload.get("requested_by", "clone_concierge"), "requested_by", 160)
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


def research_candidate(*, url: str, requested_by: str = "greenco-program-evolution-ai") -> dict:
    """Acquire one allowlisted source through the Librarian-owned Connection Checker.

    The bytes are quarantined and malware-scanned. The Matrix receives a link-only
    candidate marked pending human rights review; no external page is auto-ingested.
    """
    from urllib.parse import urlparse
    from scripts import seed_us_business_knowledge as source_adapter

    if not isinstance(url, str) or len(url) > 2000:
        raise LibrarianRequestError("Research URL is invalid or too long.")
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in source_adapter.ALLOWED_HOSTS:
        raise LibrarianRequestError("Research source is outside the HTTPS official-source allowlist.")
    source_item = next((item for item in source_adapter.SOURCES if item["url"] == url), None)
    if source_item is None:
        raise LibrarianRequestError("Only pre-reviewed URLs in the official-source manifest may be fetched.")

    import librarian_connection_checker
    result = librarian_connection_checker.run_bounded_batch(
        objective="Official-source research candidate for Librarian review",
        requested_by=requested_by,
        candidates=[{
            "url": url,
            "title": source_item["title"],
            "publisher": source_item["publisher"],
            "source_type": "official_guidance",
            "authority_level": "official_guidance",
            "jurisdiction_code": "US",
            "version_label": "candidate-" + hashlib.sha256(url.encode("utf-8")).hexdigest()[:16],
            "license_status": "link_only",
            "source_provenance": "pre-reviewed official-source manifest allowlist; full-text storage remains unauthorized pending rights review",
        }],
    )
    item = result["results"][0] if result.get("results") else {}
    return {
        "status": item.get("status", "failed"),
        "source_id": item.get("source_id"),
        "title": source_item["title"],
        "publisher": source_item["publisher"],
        "canonical_url": url,
        "review_status": item.get("review_status", "pending"),
        "license_status": "link_only",
        "quarantine_id": item.get("quarantine_id"),
        "gate_session": result.get("evidence_ref"),
        "gate_closed": (result.get("session") or {}).get("status") == "closed",
        "auto_ingested": False,
        "auto_approved": False,
        "research_is_guidance_not_authority": True,
        "rights_review_required": True,
    }


def submit_research_candidate(*, url: str, requested_by: str = "greenco-program-evolution-ai",
                              priority: int = 55) -> dict:
    """Queue a single allowlisted research fetch for the Librarian worker."""
    url = _clean(url, "url", 2000)
    requested_by = _clean(requested_by, "requested_by", 160)
    from urllib.parse import urlparse
    from scripts import seed_us_business_knowledge as source_adapter
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in source_adapter.ALLOWED_HOSTS:
        raise LibrarianRequestError("Research source is outside the HTTPS official-source allowlist.")
    if not any(item["url"] == url for item in source_adapter.SOURCES):
        raise LibrarianRequestError("Only pre-reviewed URLs in the official-source manifest may be queued.")
    if isinstance(priority, bool) or not isinstance(priority, int) or not 0 <= priority <= 100:
        raise LibrarianRequestError("priority must be an integer from 0 to 100.")
    return coordinator_work_orders.enqueue_work_order(
        source="specialist_module",
        domain="knowledge",
        objective="Librarian: fetch allowlisted research candidate for Evolver review",
        priority=priority,
        idempotency_key="librarian-research-candidate:" + hashlib.sha256(url.encode()).hexdigest(),
        required_capabilities=LIBRARIAN_CAPABILITIES,
        requires_approval=False,
        payload={
            "operation": "research_candidate",
            "url": url,
            "requested_by": requested_by,
        },
    )


def draw_for_task(ai_id: str, task: str, *, jurisdiction_code: str | None = None,
                  limit: int = 5, queue_gaps: bool = True) -> dict:
    """Draw relevant knowledge; if coverage is absent, create a Librarian request."""
    matrix.require_clone_owner()
    draw = get_agent_knowledge(ai_id, task, limit=limit, jurisdiction_code=jurisdiction_code)
    gap_request = None
    retrieval_mode = draw.get("retrieval_mode", "unknown")
    retrieval_available = retrieval_mode not in {
        "unavailable", "unknown", "client_error",
        "matrix_access_not_verified", "isolated_clone_only",
    }
    if queue_gaps and draw.get("result_count", 0) == 0 and retrieval_available:
        gap_request = submit_request(
            objective=task, subjects=AGENT_DRAW_POINTS[ai_id]["topics"],
            requested_by=ai_id, jurisdiction_code=jurisdiction_code,
            idempotency_key="draw-gap:" + hashlib.sha256((ai_id + "|" + task).encode()).hexdigest(),
        )
    if draw.get("result_count", 0):
        knowledge_state = "drawn"
    elif not retrieval_available:
        knowledge_state = "retrieval_unavailable"
    elif gap_request:
        knowledge_state = "research_gap_queued"
    else:
        knowledge_state = "not_found"
    return {**draw, "gap_request": gap_request, "knowledge_state": knowledge_state}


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


def build_worker_adapter():
    base = matrix.build_worker_adapter()

    def handle(job: dict) -> dict:
        matrix.require_clone_owner()
        payload = job.get("payload") or {}
        operation = payload.get("operation") if isinstance(payload, dict) else None
        if operation == "orchestrate_request":
            return plan_request(payload, work_order_id=job["work_order_id"])
        if operation == "connection_checker_batch":
            import librarian_connection_checker
            result = librarian_connection_checker.run_bounded_batch(
                objective=_clean(payload.get("objective"), "objective", 500),
                candidates=payload.get("candidates"),
                requested_by=_clean(payload.get("requested_by", "greenco-librarian"), "requested_by", 160),
            )
            return result
        if operation == "research_candidate":
            result = research_candidate(
                url=_clean(payload.get("url"), "url", 2000),
                requested_by=_clean(payload.get("requested_by", "greenco-program-evolution-ai"),
                                     "requested_by", 160),
            )
            return {
                "verified": result.get("status") in {"registered_pending_review", "already_in_matrix"},
                "completion_kind": "librarian_research_candidate",
                "result": result,
                "evidence_ref": result.get("gate_session") or ("librarian-research-candidate:" + job["work_order_id"]),
            }
        if operation == "retention_preview":
            import greenco_knowledge_catalog as catalog
            result = catalog.preview_retention_candidates(
                older_than_days=payload.get("older_than_days", 180),
                limit=payload.get("limit", 100),
            )
            return {
                "verified": True, "completion_kind": "knowledge_retention_dry_run",
                "result": result, "evidence_ref": "knowledge-retention-preview:" + job["work_order_id"],
            }
        if operation == "archive_preview":
            import greenco_matrix_archive as archive
            result = archive.preview_archive_candidates(
                limit=payload.get("limit", 100), document_ids=payload.get("document_ids")
            )
            return {
                "verified": True, "completion_kind": "matrix_archive_candidate_preview",
                "result": result, "evidence_ref": "matrix-archive-preview:" + job["work_order_id"],
            }
        if operation == "archive_storage_report":
            import greenco_matrix_archive as archive
            result = archive.storage_report()
            return {
                "verified": True, "completion_kind": "matrix_archive_storage_report",
                "result": result, "evidence_ref": "matrix-storage-report:" + job["work_order_id"],
            }
        if operation == "archive_approved_batch":
            import greenco_matrix_archive as archive
            # The runtime must provide a managed key adapter. Never read key bytes
            # from a work-order payload, Matrix record, or source-control setting.
            from greenco_archive_key_provider import get_archive_key
            result = archive.create_approved_archive(
                approved_by=_clean(payload.get("approved_by"), "approved_by", 160),
                approval_ref=_clean(payload.get("approval_ref"), "approval_ref", 64),
                key_provider=get_archive_key,
                limit=payload.get("limit", 100),
                document_ids=payload.get("document_ids"),
            )
            return {
                "verified": True, "completion_kind": "matrix_archive_created",
                "result": result, "evidence_ref": "matrix-archive:" + result["archive_id"],
            }
        if operation == "archive_retrieve_member":
            import greenco_matrix_archive as archive
            from greenco_archive_key_provider import get_archive_key
            raw = archive.retrieve_member(
                archive_id=_clean(payload.get("archive_id"), "archive_id", 64),
                member_path=_clean(payload.get("member_path"), "member_path", 500),
                key_provider=get_archive_key,
            )
            return {
                "verified": True, "completion_kind": "matrix_archive_member_retrieved",
                "result": {"byte_count": len(raw), "content_sha256": hashlib.sha256(raw).hexdigest()},
                "evidence_ref": "matrix-archive-member:" + payload["archive_id"],
            }
        if operation == "archive_restore_test":
            import greenco_matrix_archive as archive
            from greenco_archive_key_provider import get_archive_key
            result = archive.restore_archive_to_new_directory(
                archive_id=_clean(payload.get("archive_id"), "archive_id", 64),
                approved_by=_clean(payload.get("approved_by"), "approved_by", 160),
                approval_ref=_clean(payload.get("approval_ref"), "approval_ref", 64),
                key_provider=get_archive_key,
            )
            return {
                "verified": bool(result.get("verified")),
                "completion_kind": "matrix_archive_restore_test",
                "result": result, "evidence_ref": "matrix-archive-restore:" + result["archive_id"],
            }
        if operation == "completion_draw":
            ai_id = _clean(payload.get("ai_id", "greenco-concierge-evolution-test"), "ai_id", 120)
            task = _clean(payload.get("task"), "task", MAX_OBJECTIVE_CHARS)
            result = complete_task_knowledge_check(
                ai_id, task, jurisdiction_code=payload.get("jurisdiction_code")
            )
            return {
                "verified": True, "completion_kind": "task_knowledge_coverage_draw",
                "result": result, "evidence_ref": "librarian-draw:" + job["work_order_id"],
            }
        if operation == "index_local_library":
            # Indexing is permitted only from the isolated Clone runtime.
            if coordinator_work_orders.current_service_scope() != "clone":
                raise LibrarianRequestError("Library indexing is restricted to the Clone service scope.")
            result = matrix.index_local_library()
            errors = result.get("errors", []) if isinstance(result, dict) else ["invalid_index_result"]
            complete = isinstance(result, dict) and not errors
            return {
                "verified": complete,
                "completion_kind": "librarian_library_index" if complete else "librarian_library_index_partial",
                "result": result,
                "evidence_ref": "librarian-index:" + str(result.get("run_id", job["work_order_id"])),
                "note": "Matrix ingestion completed; retrieval must still be independently tested." if complete
                        else "Matrix ingestion returned errors; review the run record before retrying.",
            }
        return base(job)

    return handle


# Request planning is an internal subordinate module. The authoritative filing-system
# identity and lifecycle registration live in greenco_knowledge_matrix.py.
