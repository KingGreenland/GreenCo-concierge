import unittest

from greenco_recovery import (
    RecoveryError, authorize_recovery, create_artifact_record, load_record,
    serialize_record, verify_artifact,
)


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.payload = b"immutable clean release bundle"
        self.record = create_artifact_record(
            artifact_id="release-2026-12-07", version="1.0.0",
            source_commit="abc123", payload=self.payload, environment="recovery",
            checks=["unit-tests", "security-review"], isolation_verified=True,
        )

    def test_valid_artifact_verifies(self):
        self.assertTrue(verify_artifact(self.record, self.payload).approved)

    def test_tampering_is_rejected(self):
        result = verify_artifact(self.record, self.payload + b"tampered")
        self.assertFalse(result.approved)
        self.assertIn("integrity", result.reason)

    def test_secrets_never_enter_clean_artifact(self):
        with self.assertRaises(RecoveryError):
            create_artifact_record(
                artifact_id="x", version="1", source_commit="abc",
                payload=self.payload, environment="recovery",
                checks=["tests"], isolation_verified=True, contains_secrets=True,
            )

    def test_customer_data_is_separate(self):
        with self.assertRaises(RecoveryError):
            create_artifact_record(
                artifact_id="x", version="1", source_commit="abc",
                payload=self.payload, environment="recovery",
                checks=["tests"], isolation_verified=True, contains_customer_data=True,
            )

    def test_requires_isolation(self):
        record = create_artifact_record(
            artifact_id="x", version="1", source_commit="abc",
            payload=self.payload, environment="recovery",
            checks=["tests"], isolation_verified=False,
        )
        self.assertFalse(verify_artifact(record, self.payload).approved)

    def test_recovery_requires_all_gates(self):
        self.assertFalse(authorize_recovery(
            self.record, self.payload, production_isolated=True,
            operator_approved=False, health_checks_passed=True,
        ).approved)
        self.assertFalse(authorize_recovery(
            self.record, self.payload, production_isolated=False,
            operator_approved=True, health_checks_passed=True,
        ).approved)
        self.assertFalse(authorize_recovery(
            self.record, self.payload, production_isolated=True,
            operator_approved=True, health_checks_passed=False,
        ).approved)
        self.assertTrue(authorize_recovery(
            self.record, self.payload, production_isolated=True,
            operator_approved=True, health_checks_passed=True,
        ).approved)

    def test_record_round_trip(self):
        restored = load_record(serialize_record(self.record))
        self.assertEqual(restored, self.record)

    def test_invalid_environment_rejected(self):
        with self.assertRaises(RecoveryError):
            create_artifact_record(
                artifact_id="x", version="1", source_commit="abc",
                payload=self.payload, environment="../prod",
                checks=["tests"], isolation_verified=True,
            )


if __name__ == "__main__":
    unittest.main()
