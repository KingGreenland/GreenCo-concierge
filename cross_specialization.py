"""Two-stage, fail-closed cross-specialization capability preparation.

This module prepares a specialist capability overlay from an approved Librarian
package and compares it with a versioned, currently evolved specialist profile.
It does not call a model, execute downloaded code, change permissions, or activate
an agent. Promotion into a live runtime remains a separately authorized step.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import Iterable


SAFE_CAPABILITY_ID = re.compile(r"^[a-z][a-z0-9_.-]{1,79}$")
PROTECTED_FIELDS = {"system_policy", "permissions", "secrets", "approval_rules", "identity"}
ALLOWED_PACKAGE_FIELDS = {
    "package_id", "version", "specialty", "capabilities", "source", "tested",
    "compatibility", "created_at",
}


class PackageValidationError(ValueError):
    """Raised when a Librarian package is malformed or unsafe to stage."""


@dataclass(frozen=True)
class Capability:
    capability_id: str
    summary: str
    evidence_ref: str
    minimum_runtime_version: str = "1"


@dataclass(frozen=True)
class SpecialistProfile:
    specialist_id: str
    primary_specialty: str
    evolved_version: str
    capabilities: tuple[str, ...]
    protected_policy_version: str = "1"


@dataclass(frozen=True)
class CrossSpecializationPlan:
    specialist_id: str
    primary_specialty: str
    source_package_id: str
    source_package_version: str
    source_digest: str
    baseline_evolved_version: str
    retained_capabilities: tuple[str, ...]
    added_capabilities: tuple[str, ...]
    already_present: tuple[str, ...]
    conflicts: tuple[str, ...]
    protected_fields_unchanged: bool
    stage: str


def _canonical_digest(package: dict) -> str:
    payload = json.dumps(package, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def validate_librarian_package(package: dict) -> tuple[Capability, ...]:
    """Validate metadata-only capability data; reject executable or policy payloads."""
    if not isinstance(package, dict):
        raise PackageValidationError("package must be an object")
    unknown = set(package) - ALLOWED_PACKAGE_FIELDS
    if unknown:
        raise PackageValidationError("unsupported package fields: " + ", ".join(sorted(unknown)))
    required = {"package_id", "version", "specialty", "capabilities", "source", "tested", "compatibility"}
    missing = required - set(package)
    if missing:
        raise PackageValidationError("missing package fields: " + ", ".join(sorted(missing)))
    if not all(isinstance(package[k], str) and package[k].strip() for k in ("package_id", "version", "specialty", "source")):
        raise PackageValidationError("package identity, version, specialty and source must be non-empty strings")
    if package["tested"] is not True:
        raise PackageValidationError("only tested Librarian packages may be staged")
    if not isinstance(package["compatibility"], list) or not package["compatibility"]:
        raise PackageValidationError("compatibility must list at least one supported specialty")
    if not isinstance(package["capabilities"], list) or not package["capabilities"]:
        raise PackageValidationError("capabilities must be a non-empty list")

    parsed = []
    seen = set()
    for item in package["capabilities"]:
        if not isinstance(item, dict) or set(item) - {"capability_id", "summary", "evidence_ref", "minimum_runtime_version"}:
            raise PackageValidationError("capability entries must contain metadata only")
        if PROTECTED_FIELDS.intersection(item):
            raise PackageValidationError("packages cannot modify protected policy or permissions")
        cap_id = item.get("capability_id")
        summary = item.get("summary")
        evidence = item.get("evidence_ref")
        if not isinstance(cap_id, str) or not SAFE_CAPABILITY_ID.fullmatch(cap_id):
            raise PackageValidationError("invalid capability_id")
        if cap_id in seen:
            raise PackageValidationError("duplicate capability_id: " + cap_id)
        if not isinstance(summary, str) or not summary.strip() or len(summary) > 500:
            raise PackageValidationError("capability summary must be 1-500 characters")
        if not isinstance(evidence, str) or not evidence.strip() or len(evidence) > 240:
            raise PackageValidationError("each capability needs a bounded evidence reference")
        seen.add(cap_id)
        parsed.append(Capability(cap_id, summary.strip(), evidence.strip(), str(item.get("minimum_runtime_version", "1"))))
    return tuple(parsed)


def prepare_cross_specialization(package: dict, profile: SpecialistProfile) -> CrossSpecializationPlan:
    """Stage Librarian update, then align it against the evolved specialist baseline."""
    capabilities = validate_librarian_package(package)
    if profile.primary_specialty not in package["compatibility"]:
        raise PackageValidationError("package is not approved as compatible with this specialist's primary specialty")
    current = set(profile.capabilities)
    incoming = {cap.capability_id for cap in capabilities}
    added = tuple(sorted(incoming - current))
    present = tuple(sorted(incoming & current))
    # Conflicts are deliberately explicit: same ID is considered already present,
    # while the package cannot replace the specialist's primary specialty.
    conflicts = ()
    return CrossSpecializationPlan(
        specialist_id=profile.specialist_id,
        primary_specialty=profile.primary_specialty,
        source_package_id=package["package_id"],
        source_package_version=package["version"],
        source_digest=_canonical_digest(package),
        baseline_evolved_version=profile.evolved_version,
        retained_capabilities=tuple(sorted(current)),
        added_capabilities=added,
        already_present=present,
        conflicts=conflicts,
        protected_fields_unchanged=True,
        stage="validated_candidate_not_promoted",
    )


def plan_as_dict(plan: CrossSpecializationPlan) -> dict:
    """Return a JSON-safe audit record with collection fields normalized to lists."""
    result = asdict(plan)
    for field in ("retained_capabilities", "added_capabilities", "already_present", "conflicts"):
        result[field] = list(result[field])
    return result
