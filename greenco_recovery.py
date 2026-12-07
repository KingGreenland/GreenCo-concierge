"""GreenCo clean-recovery release controls.

This module describes and validates release artifacts. It deliberately does not
perform cloud failover, copy databases, rotate credentials, or change DNS. Those
actions require an authenticated deployment adapter and explicit operator approval.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
import re
from typing import Iterable, Mapping

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_ENVIRONMENT = re.compile(r"^[a-z][a-z0-9_-]{1,31}$")


class RecoveryError(ValueError):
    """Raised when a recovery artifact or transition is not safe."""


@dataclass(frozen=True)
class ArtifactRecord:
    artifact_id: str
    version: str
    source_commit: str
    created_at: str
    digest_sha256: str
    environment: str
    contains_secrets: bool = False
    contains_customer_data: bool = False
    isolation_verified: bool = False
    checks: tuple[str, ...] = ()


@dataclass(frozen=True)
class RecoveryDecision:
    approved: bool
    reason: str
    artifact_id: str | None = None


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def create_artifact_record(
    *, artifact_id: str, version: str, source_commit: str, payload: bytes,
    environment: str, checks: Iterable[str], isolation_verified: bool,
    contains_secrets: bool = False, contains_customer_data: bool = False,
) -> ArtifactRecord:
    """Create a content-addressed record for an immutable, clean release bundle."""
    if not artifact_id.strip() or not version.strip() or not source_commit.strip():
        raise RecoveryError("artifact_id, version, and source_commit are required")
    if not _ENVIRONMENT.fullmatch(environment):
        raise RecoveryError("environment name is invalid")
    if not isinstance(payload, bytes) or not payload:
        raise RecoveryError("release payload must be non-empty bytes")
    normalized_checks = tuple(sorted({str(item).strip() for item in checks if str(item).strip()}))
    if not normalized_checks:
        raise RecoveryError("at least one recorded verification check is required")
    if contains_secrets:
        raise RecoveryError("clean recovery artifact must never contain secrets")
    if contains_customer_data:
        raise RecoveryError("customer data must be backed up separately from the clean release")
    return ArtifactRecord(
        artifact_id=artifact_id.strip(), version=version.strip(),
        source_commit=source_commit.strip(), created_at=_utc_now(),
        digest_sha256=hashlib.sha256(payload).hexdigest(),
        environment=environment, isolation_verified=bool(isolation_verified),
        checks=normalized_checks,
    )


def verify_artifact(record: ArtifactRecord, payload: bytes) -> RecoveryDecision:
    """Verify integrity and clean-room eligibility before recovery selection."""
    if not _SHA256.fullmatch(record.digest_sha256):
        return RecoveryDecision(False, "invalid artifact digest", record.artifact_id)
    if not isinstance(payload, bytes) or hashlib.sha256(payload).hexdigest() != record.digest_sha256:
        return RecoveryDecision(False, "artifact integrity check failed", record.artifact_id)
    if record.contains_secrets or record.contains_customer_data:
        return RecoveryDecision(False, "artifact is not clean-room eligible", record.artifact_id)
    if not record.isolation_verified:
        return RecoveryDecision(False, "recovery environment isolation is unverified", record.artifact_id)
    if not record.checks:
        return RecoveryDecision(False, "artifact has no recorded verification checks", record.artifact_id)
    return RecoveryDecision(True, "artifact integrity and clean-room checks passed", record.artifact_id)


def authorize_recovery(
    record: ArtifactRecord, payload: bytes, *, production_isolated: bool,
    operator_approved: bool, health_checks_passed: bool,
) -> RecoveryDecision:
    """Gate a recovery action; never performs the action itself."""
    integrity = verify_artifact(record, payload)
    if not integrity.approved:
        return integrity
    if not production_isolated:
        return RecoveryDecision(False, "production must be isolated before recovery", record.artifact_id)
    if not health_checks_passed:
        return RecoveryDecision(False, "recovery health checks have not passed", record.artifact_id)
    if not operator_approved:
        return RecoveryDecision(False, "explicit operator approval is required", record.artifact_id)
    return RecoveryDecision(True, "recovery is authorized for the approved artifact", record.artifact_id)


def serialize_record(record: ArtifactRecord) -> str:
    """Stable JSON representation suitable for an append-only release ledger."""
    data = asdict(record)
    data["checks"] = list(record.checks)
    return json.dumps(data, sort_keys=True, separators=(",", ":"))


def load_record(raw: str) -> ArtifactRecord:
    """Parse and validate a persisted record without trusting its contents."""
    try:
        data: Mapping[str, object] = json.loads(raw)
        record = ArtifactRecord(
            artifact_id=str(data["artifact_id"]), version=str(data["version"]),
            source_commit=str(data["source_commit"]), created_at=str(data["created_at"]),
            digest_sha256=str(data["digest_sha256"]), environment=str(data["environment"]),
            contains_secrets=bool(data.get("contains_secrets", False)),
            contains_customer_data=bool(data.get("contains_customer_data", False)),
            isolation_verified=bool(data.get("isolation_verified", False)),
            checks=tuple(str(x) for x in data.get("checks", [])),
        )
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise RecoveryError("invalid recovery artifact record") from exc
    if not record.artifact_id.strip() or not _SHA256.fullmatch(record.digest_sha256):
        raise RecoveryError("recovery artifact record failed validation")
    return record
