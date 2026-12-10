"""Append-only evidence index for Clone internal test runs.

Only compact, redacted summaries and result identifiers/statuses are logged.
The canonical detailed report remains with its caller; the event hash binds the
recorded summary to the run. PostgreSQL persistence is governed by the existing
Clone-only operational-log gate; otherwise the sink is explicitly ephemeral.
"""
from __future__ import annotations

import hashlib
import json
import re
import uuid
from collections import Counter
from typing import Any

DEFAULT_SYSTEM_ID = "greenco-concierge-evolution-test"
MAX_RESULT_ROWS = 500


class TestResultLedgerError(ValueError):
    pass


def _result_rows(report: dict) -> list[dict]:
    rows = report.get("results")
    if not isinstance(rows, list):
        rows = []
    normalized = []
    for index, row in enumerate(rows[:MAX_RESULT_ROWS]):
        if not isinstance(row, dict):
            continue
        identifier = row.get("test_id") or row.get("check_id") or row.get("ai_id") or f"result-{index + 1:04d}"
        status = row.get("status") or row.get("state")
        if not isinstance(status, str) or status not in {"passed", "failed", "error", "blocked", "not_run", "inconclusive", "ready", "degraded", "offline", "busy"}:
            if row.get("accepted") is True:
                status = "passed"
            elif row.get("accepted") is False or row.get("failed", 0):
                status = "failed"
            else:
                status = "unknown"
        normalized.append({
            "id": str(identifier)[:120],
            "status": str(status),
        })
    nested = report.get("reports")
    if isinstance(nested, list):
        for index, row in enumerate(nested[:MAX_RESULT_ROWS]):
            if not isinstance(row, dict):
                continue
            identifier = row.get("ai_id") or f"agent-{index + 1:03d}"
            status = "passed" if row.get("accepted") is True and row.get("failed", 0) == 0 else "failed"
            normalized.append({"id": str(identifier)[:120], "status": status})
    return normalized[:MAX_RESULT_ROWS]


def record_test_run(run_kind: str, report: dict, *, context: dict | None = None,
                    system_id: str = DEFAULT_SYSTEM_ID) -> dict:
    if not isinstance(run_kind, str) or not re.fullmatch(r"[a-z][a-z0-9_.-]{1,79}", run_kind):
        raise TestResultLedgerError("run_kind must be a bounded identifier.")
    if not isinstance(report, dict):
        raise TestResultLedgerError("test report must be an object.")
    if context is not None and not isinstance(context, dict):
        raise TestResultLedgerError("run context must be an object.")

    context = context or {}
    commit_sha = context.get("commit_sha")
    if commit_sha is not None and (
        not isinstance(commit_sha, str) or not re.fullmatch(r"[0-9a-f]{40}", commit_sha)
    ):
        raise TestResultLedgerError("commit_sha must be a full lowercase Git commit hash.")
    service_id = context.get("service_id")
    if service_id is not None and (not isinstance(service_id, str) or len(service_id) > 120):
        raise TestResultLedgerError("service_id is invalid.")
    profile = context.get("profile")
    if profile is not None and (not isinstance(profile, str) or len(profile) > 80):
        raise TestResultLedgerError("profile is invalid.")
    artifact_sha256 = context.get("artifact_sha256")
    if artifact_sha256 is not None and (
        not isinstance(artifact_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", artifact_sha256)
    ):
        raise TestResultLedgerError("artifact_sha256 must be a full lowercase SHA-256 hash.")
    approval_ref = context.get("approval_ref")
    if approval_ref is not None and (
        not isinstance(approval_ref, str) or not approval_ref.strip() or len(approval_ref) > 120
    ):
        raise TestResultLedgerError("approval_ref is invalid.")
    sandbox_id = context.get("sandbox_id")
    if sandbox_id is not None and (
        not isinstance(sandbox_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,120}", sandbox_id)
    ):
        raise TestResultLedgerError("sandbox_id is invalid.")
    exit_code = context.get("exit_code")
    if exit_code is not None and (
        not isinstance(exit_code, int) or isinstance(exit_code, bool) or not -255 <= exit_code <= 255
    ):
        raise TestResultLedgerError("exit_code is invalid.")

    rows = _result_rows(report)
    counts = Counter(row["status"] for row in rows)
    supplied_summary = report.get("summary") if isinstance(report.get("summary"), dict) else {}
    # Caller-provided totals are untrusted metadata. Preserve only independent
    # counters and derive pass/fail totals from the normalized result rows.
    summary = {
        key: value for key, value in supplied_summary.items()
        if key in {"tests_run", "checks_run", "source_modules_parsed"}
        and isinstance(value, int) and not isinstance(value, bool)
    }
    summary["result_rows_recorded"] = len(rows)
    summary["passed"] = counts.get("passed", 0)
    summary["failed"] = counts.get("failed", 0) + counts.get("error", 0)

    evidence = {
        "run_kind": run_kind,
        "status": str(report.get("status") or report.get("state") or ("passed" if report.get("accepted") is True else "unknown"))[:40],
        "summary": summary,
        "results": rows,
    }
    digest = hashlib.sha256(
        json.dumps(evidence, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    run_id = str(uuid.uuid4())
    safety = report.get("safety") if isinstance(report.get("safety"), dict) else {}
    raw_results = report.get("results") if isinstance(report.get("results"), list) else []
    raw_reports = report.get("reports") if isinstance(report.get("reports"), list) else []
    metadata = {
        "run_id": run_id,
        "run_kind": run_kind,
        "evidence_state": "reported_not_independently_verified",
        "independently_verified": False,
        "commit_sha": commit_sha,
        "service_id": service_id,
        "profile": profile,
        "artifact_sha256": artifact_sha256,
        "approval_ref": approval_ref,
        "sandbox_id": sandbox_id,
        "exit_code": exit_code,
        "summary": summary,
        "result_status_counts": dict(counts),
        "result_count": len(rows),
        "result_rows_truncated": len(raw_results) + len(raw_reports) > MAX_RESULT_ROWS,
        "result_sha256": digest,
        "recovery_drill_status": context.get("recovery_drill_status"),
        "execution_performed": safety.get(
            "project_code_executed", safety.get("generated_code_executed")
        ),
        "deployment_performed": safety.get("deployment_performed"),
    }
    report_status = str(report.get("status") or report.get("state") or "").lower()
    failed_report = (
        report.get("accepted") is False
        or report.get("passed") is False
        or report_status in {"failed", "degraded", "error"}
        or counts.get("failed", 0) > 0
        or counts.get("error", 0) > 0
        or counts.get("unknown", 0) > 0
    )
    warning_report = (
        report_status in {"blocked", "cancelled", "inconclusive", "not_run"}
        or counts.get("blocked", 0) > 0
        or counts.get("not_run", 0) > 0
        or counts.get("inconclusive", 0) > 0
    )
    severity = "error" if failed_report else ("warning" if warning_report else "info")
    try:
        import greenco_operational_log
        recorded = greenco_operational_log.record_event(
            system_id, "internal_test.run_recorded", severity=severity,
            correlation_id=run_id, metadata=metadata,
        )
    except Exception as exc:
        return {
            "run_id": run_id,
            "recorded": False,
            "durable": False,
            "persistence": "failed",
            "error_code": type(exc).__name__,
            "result_sha256": digest,
        }

    durable = recorded.get("durable") is True if isinstance(recorded, dict) else False
    return {
        "run_id": run_id,
        "recorded": recorded.get("recorded") is True if isinstance(recorded, dict) else False,
        "durable": durable,
        "persistence": "postgresql_append_only" if durable else "local_ephemeral_hash_chained",
        "event_id": recorded.get("event_id") if isinstance(recorded, dict) else None,
        "event_hash": recorded.get("event_hash") if isinstance(recorded, dict) else None,
        "result_sha256": digest,
        "result_count": len(rows),
    }
