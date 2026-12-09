"""Fail-closed catalog and evidence gate for the 100-case Clone qualification campaign.

This module does not execute generated programs or treat mocked tests as
end-to-end evidence. It inventories the approved campaign and refuses to
accept a case until a Clone-owned isolation attestation and independent oracle
evidence are supplied.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

CAMPAIGN_PATH = Path(__file__).resolve().parent / "docs" / "CLONE_PROGRAM_CREATION_EVOLUTION_100_CASE_QUALIFICATION.md"
EXPECTED_CASE_IDS = tuple(f"{number:03d}" for number in range(1, 101))
_CASE = re.compile(r"^- \[([ xX])\] (\d{3}) (.+?)\s*$")
_SECTION = re.compile(r"^### ([A-J])\. (.+?) \((\d{3})[–-](\d{3})\)$")
_REQUIRED_ISOLATION = (
    "egress_denied",
    "resource_limits_enforced",
    "cancellation_verified",
    "cleanup_verified",
    "immutable_artifacts",
    "audit_records",
)


class QualificationCampaignError(ValueError):
    """Invalid qualification catalog or insufficient execution evidence."""


def load_cases(repository_root: str | Path | None = None) -> list[dict[str, Any]]:
    root = Path(repository_root).resolve() if repository_root is not None else Path(__file__).resolve().parent
    if root != Path(__file__).resolve().parent:
        raise QualificationCampaignError("Qualification catalog is restricted to the active Clone source root.")
    path = root / "docs" / "CLONE_PROGRAM_CREATION_EVOLUTION_100_CASE_QUALIFICATION.md"
    try:
        source = path.read_text(encoding="utf-8")
    except OSError:
        raise QualificationCampaignError("The 100-case qualification catalog is unavailable.") from None

    cases = []
    section = None
    section_title = None
    for line in source.splitlines():
        heading = _SECTION.match(line)
        if heading:
            section, section_title = heading.group(1), heading.group(2)
            continue
        match = _CASE.match(line)
        if match:
            mark, case_id, title = match.groups()
            cases.append({
                "case_id": case_id,
                "title": title,
                "section": section,
                "section_title": section_title,
                "catalog_state": "catalog_checked" if mark.lower() == "x" else "pending",
            })
    ids = [item["case_id"] for item in cases]
    if len(cases) != 100 or tuple(ids) != EXPECTED_CASE_IDS:
        raise QualificationCampaignError(
            "Qualification catalog must contain exactly 100 unique, ordered cases numbered 001–100."
        )
    if any(not item["section"] for item in cases):
        raise QualificationCampaignError("Every qualification case must belong to a reviewed campaign section.")
    return cases


def preflight(repository_root: str | Path | None = None, sandbox_status: dict | None = None) -> dict:
    """Return truthful campaign readiness; never launches a sandbox or executes code."""
    cases = load_cases(repository_root)
    if sandbox_status is None:
        import sandbox_runner
        sandbox_status = sandbox_runner.status()
    if not isinstance(sandbox_status, dict):
        raise QualificationCampaignError("Sandbox readiness must be a status object.")

    provider = sandbox_status.get("provider")
    isolation = sandbox_status.get("isolation_controls", {})
    clone_owned = provider == "clone_owned" and isinstance(isolation, dict)
    missing_controls = [key for key in _REQUIRED_ISOLATION if isolation.get(key) is not True] if clone_owned else list(_REQUIRED_ISOLATION)
    gate_ready = (
        clone_owned and not missing_controls
        and sandbox_status.get("isolation_attestation_verified") is True
        and sandbox_status.get("execution_enabled") is True
    )
    checked = sum(item["catalog_state"] == "catalog_checked" for item in cases)
    return {
        "campaign": "clone_program_creation_and_evolution_qualification",
        "case_count": len(cases),
        "cases": cases,
        "catalog_checked": checked,
        "end_to_end_cases_executed": 0,
        "end_to_end_cases_passed": 0,
        "gate": "ready_for_per_run_owner_approval" if gate_ready else "blocked",
        "execution_gate_ready": bool(gate_ready),
        "execution_authorized": False,
        "per_run_owner_approval_required": True,
        "sandbox_provider": provider or "unknown",
        "missing_isolation_controls": missing_controls,
        "safety": {
            "generated_code_executed": False,
            "network_accessed": False,
            "database_accessed": False,
            "repository_mutated": False,
            "deployment_performed": False,
        },
        "block_reason": None if gate_ready else "A Clone-owned runner with independently verified isolation controls is not available.",
    }


def validate_case_evidence(case_id: str, evidence: dict, sandbox_status: dict) -> dict:
    """Validate an evidence envelope; this does not persist or mark a case passed."""
    if case_id not in EXPECTED_CASE_IDS:
        raise QualificationCampaignError("Unknown qualification case ID.")
    if not isinstance(evidence, dict) or not isinstance(sandbox_status, dict):
        raise QualificationCampaignError("Case evidence and sandbox attestation must be objects.")
    if sandbox_status.get("provider") != "clone_owned" or sandbox_status.get("execution_enabled") is not True:
        raise QualificationCampaignError("End-to-end evidence requires an enabled Clone-owned runner.")
    isolation = sandbox_status.get("isolation_controls", {})
    if not isinstance(isolation, dict) or any(isolation.get(key) is not True for key in _REQUIRED_ISOLATION):
        raise QualificationCampaignError("All required sandbox isolation controls must be independently verified.")
    if evidence.get("per_run_owner_approval") is not True:
        raise QualificationCampaignError("A specific owner approval is required for each execution run.")
    approval_ref = evidence.get("approval_ref")
    if not isinstance(approval_ref, str) or not approval_ref.strip() or len(approval_ref) > 300:
        raise QualificationCampaignError("A bounded per-run owner approval reference is required.")
    if evidence.get("execution_mode") != "exact_artifact_in_clone_sandbox":
        raise QualificationCampaignError("Mocked, static, or host-subprocess evidence cannot qualify an end-to-end case.")
    if evidence.get("independent_oracle_passed") is not True:
        raise QualificationCampaignError("An independent expected-result oracle must pass.")
    for key in ("artifact_sha256", "oracle_sha256"):
        if not isinstance(evidence.get(key), str) or not re.fullmatch(r"[0-9a-f]{64}", evidence[key]):
            raise QualificationCampaignError("Artifact and oracle SHA-256 hashes are required.")
    evidence_ref = evidence.get("evidence_ref")
    if not isinstance(evidence_ref, str) or not evidence_ref.strip() or len(evidence_ref) > 500:
        raise QualificationCampaignError("A bounded evidence reference is required.")
    return {
        "case_id": case_id,
        "evidence_validated": True,
        "case_status": "awaiting_independent_review",
        "case_marked_passed": False,
        "persisted": False,
        "per_run_owner_approval_verified": True,
        "final_owner_acceptance_approved": False,
    }
