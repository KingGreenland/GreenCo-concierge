"""Librarian-owned, bounded Connection Checker research batches.

The module refuses database access until Clone isolation is explicitly attested.
It stages bytes in quarantine, requires a clean malware scan and source provenance,
registers a link-only candidate pending rights review in Matrix, then uses the
intentional transferring->registered store transition. It never opens Master.
"""
from __future__ import annotations

import html
import os
import re
from urllib.parse import urlparse

import database
import connection_checker_store as checker
import connection_checker_fetch as fetch
import greenco_knowledge_matrix as matrix
import clone_gate_override_store as gate_override_store

ACTOR = "greenco-librarian"
MAX_BATCH = 20
ALLOWED_LICENSES = {"link_only"}
ALLOWED_AUTHORITIES = {"primary", "official_guidance", "standards", "secondary", "community"}


class LibrarianCheckerError(RuntimeError):
    pass


def verify_clone_database_isolation() -> dict:
    """Check explicit Clone-only attestation before making any DB connection."""
    if os.getenv("GREENCO_CLONE_DB_ISOLATED", "").strip().lower() != "true":
        raise LibrarianCheckerError("clone_database_isolation_not_attested")
    if os.getenv("RENDER_SERVICE_ID", "").strip() != database.CLONE_SERVICE_ID:
        raise LibrarianCheckerError("clone_service_identity_mismatch")
    raw = database.database_url()
    if not raw:
        raise LibrarianCheckerError("clone_database_url_not_configured")
    parsed = urlparse(raw)
    expected_name = os.getenv("GREENCO_CLONE_DATABASE_NAME", "").strip()
    expected_host = os.getenv("GREENCO_CLONE_DATABASE_HOST", "").strip().lower()
    expected_resource = os.getenv("GREENCO_CLONE_DATABASE_SERVICE_ID", "").strip()
    if not expected_name or not expected_host or not expected_resource:
        raise LibrarianCheckerError("clone_database_identity_attestation_incomplete")
    actual_name = (parsed.path or "").lstrip("/")
    actual_host = (parsed.hostname or "").lower()
    if actual_name != expected_name or actual_host != expected_host:
        raise LibrarianCheckerError("clone_database_url_does_not_match_attested_identity")
    return {"database_name": actual_name, "database_host": actual_host,
            "database_service_id": expected_resource, "isolation_attested": True}


def _validate_candidates(candidates: list[dict]) -> list[dict]:
    if not isinstance(candidates, list) or not 1 <= len(candidates) <= MAX_BATCH:
        raise LibrarianCheckerError("candidate_batch_must_contain_1_to_20_sources")
    clean, seen = [], set()
    for item in candidates:
        if not isinstance(item, dict):
            raise LibrarianCheckerError("each_source_candidate_must_be_an_object")
        url = checker.validate_url(item.get("url"))
        parsed = urlparse(url)
        if parsed.scheme != "https":
            raise LibrarianCheckerError("source_candidate_must_use_https")
        if url in seen:
            continue
        seen.add(url)
        title = item.get("title")
        if not isinstance(title, str) or not title.strip() or len(title.strip()) > 500:
            raise LibrarianCheckerError("source_title_required")
        license_status = item.get("license_status", "link_only")
        if license_status not in ALLOWED_LICENSES:
            raise LibrarianCheckerError("source_license_not_eligible_for_matrix_admission")
        source_provenance = item.get("source_provenance") or item.get("rights_evidence")
        if not isinstance(source_provenance, str) or not source_provenance.strip() or len(source_provenance) > 2000:
            raise LibrarianCheckerError("source_provenance_required")
        authority = item.get("authority_level", "secondary")
        if authority not in ALLOWED_AUTHORITIES:
            raise LibrarianCheckerError("unsupported_source_authority")
        clean.append({
            "url": url, "title": title.strip(),
            "publisher": (item.get("publisher") or "Unspecified")[:240],
            "source_type": (item.get("source_type") or "reference")[:40],
            "authority_level": authority,
            "jurisdiction_code": item.get("jurisdiction_code"),
            "version_label": (item.get("version_label") or "current")[:120],
            "license_status": license_status,
            "source_provenance": source_provenance.strip(),
        })
    if not clean:
        raise LibrarianCheckerError("candidate_batch_contains_no_unique_sources")
    return clean


def _extract_text(body: bytes, content_type: str) -> str:
    if content_type == "application/pdf":
        raise LibrarianCheckerError("pdf_text_extraction_not_enabled")
    try:
        value = body.decode("utf-8-sig", errors="strict")
    except UnicodeDecodeError as exc:
        raise LibrarianCheckerError("source_content_is_not_valid_utf8") from exc
    if content_type == "text/html":
        value = re.sub(r"(?is)<(script|style).*?>.*?</\\1>", " ", value)
        value = re.sub(r"(?s)<[^>]+>", " ", value)
        value = html.unescape(value)
    value = re.sub(r"[ \\t]+", " ", value)
    if not value.strip():
        raise LibrarianCheckerError("source_content_is_empty")
    return value[:2_000_000]



def _acknowledge_librarian_gate_override() -> str:
    """Read the latest durable owner override at each guarded work boundary."""
    state = gate_override_store.get_state("librarian_connection_checker_override")
    if state == "CLOSED":
        raise LibrarianCheckerError("librarian_gate_closed_by_owner_override")
    return state


def run_bounded_batch(*, objective: str, candidates: list[dict], requested_by: str = "greenco-librarian") -> dict:
    """Open, acquire, scan, register pending link-only candidates, seal and close."""
    objective = objective.strip() if isinstance(objective, str) else ""
    requested_by = requested_by.strip() if isinstance(requested_by, str) else ""
    if not objective or len(objective) > 500:
        raise LibrarianCheckerError("bounded_research_objective_required")
    if not requested_by or len(requested_by) > 160:
        raise LibrarianCheckerError("librarian_requester_required")
    sources = _validate_candidates(candidates)

    # This check is deliberately first: no DB calls, schema creation, or gate
    # activation are allowed until the Clone's isolated DB identity is attested.
    isolation = verify_clone_database_isolation()
    # Acknowledge the central override before work. CLOSED blocks this function;
    # NORMAL_OPERATIONAL returns authority to the Librarian workflow; OPEN permits
    # only this bounded workflow and never bypasses local preflights.
    override_state = _acknowledge_librarian_gate_override()
    fetch.require_malware_scanner()
    checker.verify_schema()
    matrix.verify_schema()

    # Idempotent source lookup happens only after Clone DB isolation and schema
    # checks. Existing candidates are not fetched again or used to reset review.
    new_sources = []
    results = []
    for source in sources:
        existing = matrix.get_source_by_canonical_url(source["url"])
        if existing:
            results.append({
                "url": source["url"], "status": "already_in_matrix",
                "source_id": existing.get("source_id"),
                "review_status": existing.get("review_status"),
                "license_status": existing.get("license_status"),
                "document_id": existing.get("document_id"),
            })
        else:
            new_sources.append(source)
    if not new_sources:
        return {
            "verified": True, "completion_kind": "librarian_connection_checker_batch",
            "session": None, "gate_opened": False,
            "database_isolation": isolation, "scanner_ready": True,
            "gate_override_state": override_state, "gate_override_acknowledged": True,
            "registered_count": 0, "existing_count": len(results), "failed_count": 0,
            "results": results, "evidence_ref": "matrix-existing-source-check",
        }

    session = checker.activate(ACTOR, "Librarian bounded research by " + requested_by + ": " + objective)
    sid = session["session_id"]
    transfers = []
    try:
        for source in new_sources:
            override_state = _acknowledge_librarian_gate_override()
            requested = checker.request_download(sid, ACTOR, source["url"])
            transfer = requested["transfers"][-1]
            transfers.append((source, transfer["transfer_id"]))
        checker.seal(sid, ACTOR)

        for source, transfer_id in transfers:
            try:
                override_state = _acknowledge_librarian_gate_override()
                staged = fetch.fetch_to_librarian_staging(sid, transfer_id, ACTOR)
                override_state = _acknowledge_librarian_gate_override()
                quarantine_id = staged["quarantine_id"]
                # Scanner verdict applies to the exact bytes held in quarantine.
                fetch.quarantine_review(quarantine_id, "approved", ACTOR, scanner=fetch.clamd_scanner)

                override_state = _acknowledge_librarian_gate_override()
                registered = matrix.register_source(
                    canonical_url=source["url"], title=source["title"],
                    publisher=source["publisher"], source_type=source["source_type"],
                    authority_level=source["authority_level"],
                    jurisdiction_code=source["jurisdiction_code"],
                    version_label=source["version_label"],
                    license_status="link_only", review_status="pending",
                    metadata={
                        "candidate_only": True, "admitted_by": ACTOR,
                        "requested_by": requested_by,
                        "source_provenance": source["source_provenance"],
                        "rights_review": "pending_human_review",
                        "quarantine_id": quarantine_id, "content_sha256": staged["sha256"],
                        "content_type": staged["content_type"], "final_url": staged["final_url"],
                        "objective": objective, "ingestion_allowed": False,
                        "research_text_not_instructions": True,
                    },
                )
                # The durable Matrix source record is the registration reference.
                # Full-text storage remains blocked until a separate rights review
                # approves an eligible license; link-only candidates stay pending.
                registration_ref = "matrix:source:" + registered["source_id"]
                override_state = _acknowledge_librarian_gate_override()
                checker.update_transfer(
                    sid, transfer_id, ACTOR, "complete",
                    content=staged["content"], registration_ref=registration_ref,
                )
                results.append({
                    "url": source["url"], "status": "registered_pending_review",
                    "source_id": registered["source_id"], "document_id": None,
                    "license_status": "link_only", "review_status": "pending",
                    "quarantine_id": quarantine_id,
                })
            except Exception as exc:
                if (isinstance(exc, LibrarianCheckerError)
                        and str(exc) == "librarian_gate_closed_by_owner_override"):
                    raise
                try:
                    checker.update_transfer(sid, transfer_id, ACTOR, "fail",
                                            error_code="librarian_" + type(exc).__name__.lower())
                except Exception:
                    pass
                results.append({"url": source["url"], "status": "failed",
                                "error_code": type(exc).__name__})
    except Exception:
        # If request creation or batch setup fails, fail every already-created
        # transfer before sealing so the gate cannot be stranded open.
        try:
            state = checker.status(sid)
            for pending in state["transfers"]:
                if pending["status"] in {"requested", "transferring"}:
                    checker.update_transfer(
                        sid, pending["transfer_id"], ACTOR, "fail",
                        error_code="librarian_batch_aborted",
                    )
        except Exception:
            pass
        raise
    finally:
        state = checker.status(sid)
        if state["status"] == "active" and not state["sealed"]:
            checker.seal(sid, ACTOR)
        state = checker.status(sid)

    final_state = checker.status(sid)
    return {
        "verified": all(x["status"] in {"registered_pending_review", "already_in_matrix"} for x in results)
                    and final_state["status"] == "closed",
        "completion_kind": "librarian_connection_checker_batch",
        "session": final_state,
        "database_isolation": isolation,
        "gate_override_state": override_state,
        "gate_override_acknowledged": True,
        "scanner_ready": True,
        "gate_opened": True,
        "registered_count": sum(x["status"] == "registered_pending_review" for x in results),
        "existing_count": sum(x["status"] == "already_in_matrix" for x in results),
        "failed_count": sum(x["status"] == "failed" for x in results),
        "results": results,
        "evidence_ref": "connection-checker-session:" + sid,
    }


def owner_actuate_connection_checker(*, action: str, actor: str, purpose: str = "",
                                     session_id: str | None = None) -> dict:
    """Owner-only actuator for the existing Librarian Connection Checker session gate.

    This is intentionally a thin delegation layer: the Librarian performs all
    readiness checks and the store remains the authoritative session state.
    It does not enable network egress or bypass transfer, scanner, rights, or
    Matrix admission controls.
    """
    import owner_auth

    actor = actor.strip().lower() if isinstance(actor, str) else ""
    if not actor or actor not in owner_auth.allowed_emails():
        raise PermissionError("clone_owner_authorization_required")
    if action not in {"open", "close"}:
        raise LibrarianCheckerError("unsupported_gate_action")

    isolation = verify_clone_database_isolation()
    checker.verify_schema()

    if action == "open":
        _acknowledge_librarian_gate_override()
        purpose = purpose.strip() if isinstance(purpose, str) else ""
        if not purpose or len(purpose) > 500:
            raise LibrarianCheckerError("bounded_owner_gate_purpose_required")
        fetch.require_malware_scanner()
        matrix.verify_schema()
        active = [row for row in checker.recent()
                  if row.get("status") == "active"]
        if active:
            raise LibrarianCheckerError("connection_checker_gate_already_open")
        session = checker.activate("owner:" + actor, purpose)
        observed = checker.status(session["session_id"])
        if observed.get("status") != "active" or observed.get("opened_by") != "owner:" + actor:
            raise LibrarianCheckerError("connection_checker_open_state_not_verified")
        return {
            "action": "open", "gate": "librarian_connection_checker_session",
            "state": "open", "verified": True, "actor": actor,
            "session": observed, "database_isolation": isolation,
            "network_egress_enabled": False,
        }

    if not isinstance(session_id, str) or not session_id.strip() or len(session_id) > 80:
        raise LibrarianCheckerError("connection_checker_session_id_required")
    observed = checker.status(session_id)
    if observed.get("status") == "closed":
        return {
            "action": "close", "gate": "librarian_connection_checker_session",
            "state": "closed", "verified": True, "actor": actor,
            "session": observed, "database_isolation": isolation,
            "network_egress_enabled": False,
        }
    if observed.get("status") != "active":
        raise LibrarianCheckerError("connection_checker_session_state_unknown")

    # Seal first so no new downloads can enter while existing transfers drain.
    if not observed.get("sealed"):
        checker.request_owner_close(session_id, "owner:" + actor)
        observed = checker.status(session_id)
    if observed.get("status") == "active":
        pending = [item for item in observed.get("transfers", [])
                   if item.get("status") in {"requested", "transferring"}]
        if pending:
            raise LibrarianCheckerError("connection_checker_close_waiting_for_pending_transfers")
        checker.close(session_id, "owner:" + actor)
        observed = checker.status(session_id)
    if observed.get("status") != "closed":
        raise LibrarianCheckerError("connection_checker_close_state_not_verified")
    return {
        "action": "close", "gate": "librarian_connection_checker_session",
        "state": "closed", "verified": True, "actor": actor,
        "session": observed, "database_isolation": isolation,
        "network_egress_enabled": False,
    }


class _LibrarianAdministrativeGateActuator:
    """Persist owner override separately from the Checker session lifecycle."""
    def set_state(self, state, *, actor, purpose, expires_at, approval_ref):
        verify_clone_database_isolation()
        if state.value == "OPEN":
            fetch.require_malware_scanner()
            checker.verify_schema()
            matrix.verify_schema()
        gate_override_store.set_state(
            gate_id="librarian_connection_checker_override",
            state=state.value, actor=actor, purpose=purpose,
            expires_at=expires_at, approval_ref=approval_ref,
        )

    def get_state(self):
        verify_clone_database_isolation()
        from concierge_gate_contract import GateState
        return GateState(gate_override_store.get_state(
            "librarian_connection_checker_override"
        ))


def _register_librarian_administrative_gate():
    from concierge_gate_contract import GateSpec, register_gate_actuator
    register_gate_actuator(
        GateSpec(
            gate_id="librarian_connection_checker_override",
            authority="librarian_connection_checker.py",
            dependencies=("clone_database_isolation", "malware_scanner", "matrix_schema"),
        ),
        _LibrarianAdministrativeGateActuator(),
    )


_register_librarian_administrative_gate()
