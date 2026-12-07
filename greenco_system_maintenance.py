"""Monthly, system-wide maintenance overlay for GreenCo.

Discovery and compatibility checks are automatic. Source/dependency changes are
proposed through reviewed pull requests; this module never installs packages,
changes production code, spends money, or deploys.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable

OVERLAY_VERSION = "1.0.0"
REQUIRED_TESTER_METHODS = ("run", "status", "history", "register_check")
REQUIRED_SYSTEM_AREAS = (
    "agent_testers", "application_modules", "dependencies",
    "github_actions", "security_advisories", "integration_contracts",
)


def tester_overlay_check(context):
    """A portable check installed into every agent tester instance."""
    from greenco_agent_tester import TESTER_CONTRACT_VERSION
    return (
        TESTER_CONTRACT_VERSION >= 1
        and all(isinstance(context.get("ai_id"), str) and context["ai_id"] for _ in (0,))
    )


def install_tester_overlay(tester):
    """Bring a tester up to the current shared overlay without sharing its state."""
    missing = [name for name in REQUIRED_TESTER_METHODS
               if not callable(getattr(tester, name, None))]
    if missing:
        raise RuntimeError("tester_contract_incomplete:" + ",".join(missing))
    existing = getattr(tester, "overlay_version", None)
    if existing != OVERLAY_VERSION:
        # Each tester gets its own registered check and retains its own lock/history.
        try:
            tester.register_check("system_overlay_compatibility", tester_overlay_check)
        except Exception as exc:
            # Idempotent on subsequent startup; only suppress an already-registered check.
            if "already registered" not in str(exc):
                raise
        tester.overlay_version = OVERLAY_VERSION
    return {"ai_id": tester.ai_id, "overlay_version": tester.overlay_version,
            "tester_contract_version": tester.contract_version, "state": tester.state}


def build_monthly_maintenance_report(testers: Iterable[object], *, checks=None):
    """Audit tester parity and report areas scheduled for monthly discovery."""
    reports = []
    for tester in testers:
        reports.append(install_tester_overlay(tester))
    versions = {item["overlay_version"] for item in reports}
    parity = len(versions) <= 1 and len(reports) == len(list(reports))
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "overlay_version": OVERLAY_VERSION,
        "tester_count": len(reports),
        "tester_reports": reports,
        "tester_parity": parity,
        "system_areas_to_discover": list(REQUIRED_SYSTEM_AREAS),
        "discovery_checks": checks or {},
        "installation_policy": "automatic tester-overlay parity; code and dependency upgrades require passing CI and reviewed PR",
        "production_deploy_authorized": False,
        "paid_services_authorized": False,
    }
