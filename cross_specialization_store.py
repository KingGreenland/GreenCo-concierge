"""Persistent staging bridge for Librarian packages and specialist registry.

Only approved, tested packages can be staged. Candidate creation never promotes
or activates a specialist. Registry/package approvals are owner-side operations.
"""
from __future__ import annotations

import json
from contextlib import contextmanager

import database
from cross_specialization import (
    PackageValidationError,
    SpecialistProfile,
    plan_as_dict,
    prepare_cross_specialization,
    validate_librarian_package,
)


def register_librarian_package(package: dict) -> dict:
    """Store package metadata as pending; registration is not approval."""
    validate_librarian_package({**package, "tested": package.get("tested")})
    from cross_specialization import _canonical_digest
    digest = _canonical_digest(package)
    with database.connection() as conn:
        row = conn.execute(
            """
            INSERT INTO librarian_capability_packages
                (package_id, version, specialty, package_json, package_sha256, approval_status)
            VALUES (%s, %s, %s, %s::jsonb, %s, 'pending')
            ON CONFLICT (package_id, version) DO NOTHING
            RETURNING package_id, version, package_sha256, approval_status, created_at
            """,
            (package["package_id"], package["version"], package["specialty"],
             json.dumps(package), digest),
        ).fetchone()
        if row is None:
            raise ValueError("Package version is already registered; use the existing audited record")
        return dict(row)


def approve_librarian_package(package_id: str, version: str, approved_by: str) -> dict:
    approver = str(approved_by).strip()
    if not approver or len(approver) > 180:
        raise ValueError("A recorded approving owner/reviewer identity is required")
    with database.connection() as conn:
        row = conn.execute(
            """
            UPDATE librarian_capability_packages
            SET approval_status = 'approved', approved_by = %s, approved_at = NOW()
            WHERE package_id = %s AND version = %s AND approval_status = 'pending'
            RETURNING package_id, version, package_sha256, approval_status, approved_by, approved_at
            """,
            (approver, package_id, version),
        ).fetchone()
        if row is None:
            raise ValueError("Pending package not found; already reviewed packages cannot be silently re-approved")
        return dict(row)


def register_specialist(profile: SpecialistProfile, lifecycle_status: str = "standby") -> dict:
    if lifecycle_status not in {"active", "standby", "disabled"}:
        raise ValueError("Invalid specialist lifecycle status")
    with database.connection() as conn:
        row = conn.execute(
            """
            INSERT INTO specialist_registry
                (specialist_id, primary_specialty, evolved_version, capability_ids,
                 protected_policy_version, lifecycle_status)
            VALUES (%s, %s, %s, %s::jsonb, %s, %s)
            ON CONFLICT (specialist_id) DO NOTHING
            RETURNING specialist_id, primary_specialty, evolved_version, lifecycle_status
            """,
            (profile.specialist_id, profile.primary_specialty, profile.evolved_version,
             json.dumps(list(profile.capabilities)), profile.protected_policy_version, lifecycle_status),
        ).fetchone()
        if row is None:
            raise ValueError("Specialist already exists; use a versioned registry update workflow")
        return dict(row)


def stage_cross_specialization(specialist_id: str, package_id: str, package_version: str) -> dict:
    """Fetch an approved package, compare with current profile, persist candidate only."""
    with database.connection() as conn:
        package_row = conn.execute(
            """
            SELECT package_json, package_sha256
            FROM librarian_capability_packages
            WHERE package_id = %s AND version = %s AND approval_status = 'approved'
            """,
            (package_id, package_version),
        ).fetchone()
        if package_row is None:
            raise ValueError("No owner-approved Librarian package matches this version")
        specialist_row = conn.execute(
            """
            SELECT specialist_id, primary_specialty, evolved_version,
                   capability_ids, protected_policy_version, lifecycle_status
            FROM specialist_registry WHERE specialist_id = %s
            """,
            (specialist_id,),
        ).fetchone()
        if specialist_row is None:
            raise ValueError("Specialist is not registered")
        if specialist_row["lifecycle_status"] != "active":
            raise ValueError("Only an active specialist can receive a staged cross-specialization candidate")
        raw_package = package_row["package_json"]
        if isinstance(raw_package, str):
            raw_package = json.loads(raw_package)
        capabilities = specialist_row["capability_ids"]
        if isinstance(capabilities, str):
            capabilities = json.loads(capabilities)
        profile = SpecialistProfile(
            specialist_id=specialist_row["specialist_id"],
            primary_specialty=specialist_row["primary_specialty"],
            evolved_version=specialist_row["evolved_version"],
            capabilities=tuple(capabilities),
            protected_policy_version=specialist_row["protected_policy_version"],
        )
        plan = prepare_cross_specialization(raw_package, profile)
        plan_data = plan_as_dict(plan)
        if plan.source_digest != package_row["package_sha256"]:
            raise ValueError("Stored package digest does not match its content; staging blocked")
        candidate = conn.execute(
            """
            INSERT INTO cross_specialization_candidates
                (specialist_id, package_id, package_version, package_sha256,
                 baseline_evolved_version, candidate_json, candidate_status)
            VALUES (%s, %s, %s, %s, %s, %s::jsonb, 'validated_candidate')
            RETURNING id, specialist_id, package_id, package_version,
                      baseline_evolved_version, candidate_status, created_at
            """,
            (specialist_id, package_id, package_version, plan.source_digest,
             profile.evolved_version, json.dumps(plan_data)),
        ).fetchone()
        result = dict(candidate)
        result["plan"] = plan_data
        return result
