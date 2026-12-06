import json
import unittest
from contextlib import contextmanager
from unittest.mock import patch

import cross_specialization_store as store
from cross_specialization import SpecialistProfile, _canonical_digest


def approved_package():
    return {
        "package_id": "research-basics",
        "version": "2.1.0",
        "specialty": "research",
        "source": "librarian://approved/research-basics",
        "tested": True,
        "compatibility": ["research", "requirements"],
        "capabilities": [
            {"capability_id": "source_triage", "summary": "Rank sources.", "evidence_ref": "test:1"},
            {"capability_id": "citation_audit", "summary": "Audit citations.", "evidence_ref": "test:2"},
        ],
    }


class Cursor:
    def __init__(self, row):
        self.row = row

    def fetchone(self):
        return self.row


class FakeConnection:
    def __init__(self, package_row, specialist_row, candidate_row=None):
        self.package_row = package_row
        self.specialist_row = specialist_row
        self.candidate_row = candidate_row or {
            "id": 91,
            "specialist_id": "specialist-04",
            "package_id": "research-basics",
            "package_version": "2.1.0",
            "baseline_evolved_version": "evolved-17",
            "candidate_status": "validated_candidate",
            "created_at": "test-time",
        }

    def execute(self, sql, params=()):
        if "FROM librarian_capability_packages" in sql:
            return Cursor(self.package_row)
        if "FROM specialist_registry" in sql:
            return Cursor(self.specialist_row)
        if "INSERT INTO cross_specialization_candidates" in sql:
            return Cursor(self.candidate_row)
        raise AssertionError("Unexpected SQL in unit test: " + sql)


class CrossSpecializationStoreTests(unittest.TestCase):
    def test_stage_fetches_approved_package_and_active_specialist(self):
        package = approved_package()
        specialist = {
            "specialist_id": "specialist-04",
            "primary_specialty": "requirements",
            "evolved_version": "evolved-17",
            "capability_ids": ["brief_analysis", "source_triage"],
            "protected_policy_version": "policy-3",
            "lifecycle_status": "active",
        }
        fake = FakeConnection(
            {"package_json": package, "package_sha256": _canonical_digest(package)},
            specialist,
        )

        @contextmanager
        def connection():
            yield fake

        with patch.object(store.database, "connection", connection):
            result = store.stage_cross_specialization("specialist-04", "research-basics", "2.1.0")

        self.assertEqual(result["candidate_status"], "validated_candidate")
        self.assertEqual(result["plan"]["added_capabilities"], ["citation_audit"])
        self.assertEqual(result["plan"]["baseline_evolved_version"], "evolved-17")
        self.assertEqual(result["plan"]["stage"], "validated_candidate_not_promoted")

    def test_digest_mismatch_blocks_staging(self):
        package = approved_package()
        specialist = {
            "specialist_id": "specialist-04",
            "primary_specialty": "requirements",
            "evolved_version": "evolved-17",
            "capability_ids": ["brief_analysis"],
            "protected_policy_version": "policy-3",
            "lifecycle_status": "active",
        }
        fake = FakeConnection(
            {"package_json": package, "package_sha256": "0" * 64},
            specialist,
        )

        @contextmanager
        def connection():
            yield fake

        with patch.object(store.database, "connection", connection):
            with self.assertRaisesRegex(ValueError, "digest"):
                store.stage_cross_specialization("specialist-04", "research-basics", "2.1.0")

    def test_inactive_specialist_cannot_be_staged(self):
        package = approved_package()
        specialist = {
            "specialist_id": "specialist-04",
            "primary_specialty": "requirements",
            "evolved_version": "evolved-17",
            "capability_ids": ["brief_analysis"],
            "protected_policy_version": "policy-3",
            "lifecycle_status": "standby",
        }
        fake = FakeConnection(
            {"package_json": package, "package_sha256": _canonical_digest(package)},
            specialist,
        )

        @contextmanager
        def connection():
            yield fake

        with patch.object(store.database, "connection", connection):
            with self.assertRaisesRegex(ValueError, "active specialist"):
                store.stage_cross_specialization("specialist-04", "research-basics", "2.1.0")


if __name__ == "__main__":
    unittest.main()
