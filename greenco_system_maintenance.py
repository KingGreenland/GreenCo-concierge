"""System-wide tester overlay and monthly maintenance reporting.

Overlay changes are synchronized across every registered per-agent tester.
Dependency/source upgrades are discovered and proposed for review; this module
never deploys, spends money, changes production policy, or accesses secrets.
"""
from __future__ import annotations

import threading
from datetime import datetime, timezone
from typing import Iterable

import greenco_operational_log as operational_log

OVERLAY_VERSION = "1.1.0"
REQUIRED_TESTER_METHODS = ("run", "status", "history", "register_check")
REQUIRED_SYSTEM_AREAS = (
    "agent_testers", "application_modules", "dependencies",
    "github_actions", "security_advisories", "integration_contracts",
)

_REGISTRY_LOCK = threading.RLock()
_REGISTERED_TESTERS = {}


def tester_overlay_check(context):
    """Portable compatibility check installed independently in every tester."""
    from greenco_agent_tester import TESTER_CONTRACT_VERSION
    ai_id = context.get("ai_id")
    return TESTER_CONTRACT_VERSION >= 1 and isinstance(ai_id, str) and bool(ai_id.strip())


def _apply_overlay(tester):
    missing = [name for name in REQUIRED_TESTER_METHODS
               if not callable(getattr(tester, name, None))]
    if missing:
        raise RuntimeError("tester_contract_incomplete:" + ",".join(missing))
    check_name = "system_overlay_compatibility_" + OVERLAY_VERSION.replace(".", "_")
    if getattr(tester, "overlay_version", None) != OVERLAY_VERSION:
        try:
            tester.register_check(check_name, tester_overlay_check)
        except Exception as exc:
            message = str(exc).lower()
            if "already registered" not in message:
                if "busy" in message:
                    return {"ai_id": tester.ai_id, "overlay_version": tester.overlay_version,
                            "target_overlay_version": OVERLAY_VERSION,
                            "state": tester.state, "upgrade_pending": True}
                raise
        tester.overlay_version = OVERLAY_VERSION
    return {"ai_id": tester.ai_id, "overlay_version": tester.overlay_version,
            "tester_contract_version": tester.contract_version,
            "state": tester.state, "upgrade_pending": False}


def _synchronize_one(tester):
    """Report one tester's overlay failure without blocking independent peers."""
    ai_id = getattr(tester, "ai_id", "unknown")
    try:
        report = _apply_overlay(tester)
        operational_log.record_event(
            "greenco-system-maintenance", "maintenance.tester_overlay_checked",
            metadata={"ai_id": ai_id, "overlay_version": report.get("overlay_version"),
                      "upgrade_pending": report.get("upgrade_pending", False)},
        )
        return report
    except Exception as exc:
        operational_log.record_error(
            "greenco-system-maintenance", "tester_overlay_sync", exc,
            severity="warning", metadata={"ai_id": ai_id},
        )
        return {
            "ai_id": ai_id,
            "overlay_version": getattr(tester, "overlay_version", None),
            "target_overlay_version": OVERLAY_VERSION,
            "state": getattr(tester, "state", "unknown"),
            "upgrade_pending": True,
            "error_type": type(exc).__name__,
            "error_code": "tester_overlay_sync_failed",
        }


def synchronize_registered_testers():
    """Apply the current overlay independently; one broken tester cannot block peers."""
    with _REGISTRY_LOCK:
        testers = tuple(_REGISTERED_TESTERS.values())
    return [_synchronize_one(tester) for tester in testers]


def register_testers(testers: Iterable, *, synchronize: bool = True):
    """Register independent testers; optionally skip DB-backed overlay synchronization."""
    rows = tuple(testers)
    ids = [getattr(tester, "ai_id", None) for tester in rows]
    if any(not isinstance(ai_id, str) or not ai_id.strip() for ai_id in ids):
        raise ValueError("every tester must expose a valid ai_id")
    if len(ids) != len(set(ids)):
        raise ValueError("tester batch contains duplicate ai_id values")
    with _REGISTRY_LOCK:
        for tester in rows:
            _REGISTERED_TESTERS[tester.ai_id] = tester
    if synchronize:
        return synchronize_registered_testers()
    reports = []
    for tester in rows:
        try:
            _apply_overlay(tester)
            reports.append({
                "ai_id": tester.ai_id,
                "overlay_version": tester.overlay_version,
                "target_overlay_version": OVERLAY_VERSION,
                "upgrade_pending": False,
                "synchronization_skipped": True,
            })
        except Exception as exc:
            reports.append({
                "ai_id": tester.ai_id,
                "overlay_version": getattr(tester, "overlay_version", None),
                "target_overlay_version": OVERLAY_VERSION,
                "upgrade_pending": True,
                "synchronization_skipped": True,
                "error_type": type(exc).__name__,
                "error_code": "tester_overlay_apply_failed",
            })
    return reports


def install_tester_overlay(tester):
    """Register a tester and synchronize the overlay across the whole agent pool."""
    with _REGISTRY_LOCK:
        _REGISTERED_TESTERS[tester.ai_id] = tester
        testers = tuple(_REGISTERED_TESTERS.values())
    reports = [_synchronize_one(item) for item in testers]
    return next((row for row in reports if row["ai_id"] == tester.ai_id),
                {"ai_id": tester.ai_id, "overlay_version": None,
                 "target_overlay_version": OVERLAY_VERSION, "upgrade_pending": True,
                 "error_code": "tester_overlay_sync_failed"})


def registered_tester_status():
    """Return sanitized tester versions and states without letting one broken entry hide peers."""
    with _REGISTRY_LOCK:
        testers = tuple(_REGISTERED_TESTERS.values())
    reports = []
    for tester in testers:
        try:
            reports.append({
                "ai_id": tester.ai_id,
                "overlay_version": tester.overlay_version,
                "state": tester.state,
                "check_count": tester.status()["check_count"],
            })
        except Exception as exc:
            reports.append({
                "ai_id": getattr(tester, "ai_id", "unknown"),
                "overlay_version": getattr(tester, "overlay_version", None),
                "state": "degraded",
                "check_count": None,
                "error_type": type(exc).__name__,
                "error_code": "tester_status_unavailable",
            })
    return reports


def build_monthly_maintenance_report(testers: Iterable[object] | None = None, *, checks=None):
    """Audit tester parity and record system-wide monthly discovery evidence."""
    if testers is not None:
        for tester in testers:
            install_tester_overlay(tester)
    tester_reports = synchronize_registered_testers()
    versions = {item.get("overlay_version") for item in tester_reports}
    ids = [item["ai_id"] for item in tester_reports]
    parity = bool(tester_reports) and len(versions) == 1 and len(ids) == len(set(ids)) \
        and not any(item.get("upgrade_pending") for item in tester_reports)
    operational_log.record_event(
        "greenco-system-maintenance", "maintenance.monthly_report_generated",
        severity="info" if parity else "warning",
        metadata={"overlay_version": OVERLAY_VERSION, "tester_count": len(tester_reports),
                  "tester_parity": parity},
    )
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "overlay_version": OVERLAY_VERSION,
        "tester_count": len(tester_reports),
        "tester_reports": tester_reports,
        "tester_parity": parity,
        "system_areas_to_discover": list(REQUIRED_SYSTEM_AREAS),
        "discovery_checks": checks or {},
        "installation_policy": "automatic tester-overlay parity; code and dependency upgrades require passing CI and reviewed PR",
        "production_deploy_authorized": False,
        "paid_services_authorized": False,
    }
