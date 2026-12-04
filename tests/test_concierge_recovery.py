import unittest
from datetime import datetime, timedelta, timezone
import concierge_recovery

USER = "11111111-1111-4111-8111-111111111111"
CONCIERGE = "22222222-2222-4222-8222-222222222222"
SECRET = "correct horse battery staple 2026"

class ConciergeRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.state = {
            "profile": {"full_name": "Example Member", "preferences": {"theme": "dark"}},
            "licenses": [{"license_code": "greenco.concierge.member", "status": "active"}],
            "credentials": {"password": "must-not-be-exported", "api_key": "also-excluded"},
            "session_token": "never-export",
        }

    def device(self, network=True):
        return {"available_ram_mb": 2048, "available_storage_mb": 4096,
                "logical_cores": 4, "network_available": network, "platform": "test"}

    def test_package_round_trip_and_sensitive_field_exclusion(self):
        package, manifest = concierge_recovery.create_package(USER, CONCIERGE, self.state, SECRET)
        self.assertTrue(package.startswith(b"GCR1"))
        self.assertNotIn(b"Example Member", package)
        staged = concierge_recovery.restore_package(package, SECRET, USER, True, self.device())
        self.assertTrue(staged["verified"])
        self.assertTrue(staged["staged_only"])
        self.assertEqual(staged["state"].get("credentials"), {})
        self.assertNotIn("session_token", staged["state"])
        self.assertEqual(staged["manifest"]["user_id"], USER)
        self.assertFalse(manifest["contains_passwords_or_private_credentials"])

    def test_wrong_secret_and_tampering_fail_closed(self):
        package, _ = concierge_recovery.create_package(USER, CONCIERGE, self.state, SECRET)
        with self.assertRaises(concierge_recovery.RecoveryError):
            concierge_recovery.restore_package(package, "a completely different secret", USER, True, self.device())
        damaged = package[:-1] + bytes([package[-1] ^ 1])
        with self.assertRaises(concierge_recovery.RecoveryError):
            concierge_recovery.restore_package(damaged, SECRET, USER, True, self.device())

    def test_archive_is_bound_to_member(self):
        package, _ = concierge_recovery.create_package(USER, CONCIERGE, self.state, SECRET)
        with self.assertRaises(concierge_recovery.RecoveryError):
            concierge_recovery.restore_package(package, SECRET, "33333333-3333-4333-8333-333333333333", True, self.device())

    def test_device_confirmation_is_mandatory(self):
        package, _ = concierge_recovery.create_package(USER, CONCIERGE, self.state, SECRET)
        with self.assertRaises(concierge_recovery.RecoveryError):
            concierge_recovery.restore_package(package, SECRET, USER, False, self.device())

    def test_quarterly_schedule(self):
        now = datetime(2026, 12, 4, tzinfo=timezone.utc)
        self.assertTrue(concierge_recovery.quarterly_snapshot_due(None, now))
        self.assertFalse(concierge_recovery.quarterly_snapshot_due(now - timedelta(days=89), now))
        self.assertTrue(concierge_recovery.quarterly_snapshot_due(now - timedelta(days=90), now))

    def test_local_cloud_and_deferred_workload_modes(self):
        plan = concierge_recovery.plan_execution(self.device(), [
            {"name": "basic chat", "minimum_ram_mb": 256, "minimum_storage_mb": 100},
            {"name": "large model", "minimum_ram_mb": 8192, "minimum_storage_mb": 2048},
        ])
        self.assertEqual([x["mode"] for x in plan["workloads"]], ["local", "cloud"])
        offline = concierge_recovery.plan_execution(self.device(False), [
            {"name": "large model", "minimum_ram_mb": 8192, "minimum_storage_mb": 2048},
        ])
        self.assertEqual(offline["workloads"][0]["mode"], "deferred")

    def test_invalid_device_resources_rejected(self):
        with self.assertRaises(concierge_recovery.RecoveryError):
            concierge_recovery.assess_device({"available_ram_mb": -1, "available_storage_mb": 10, "logical_cores": 2})

    def test_invalid_member_id_rejected(self):
        with self.assertRaises(concierge_recovery.RecoveryError):
            concierge_recovery.create_package("not-a-uuid", CONCIERGE, {}, SECRET)


    def test_non_finite_numbers_are_rejected_from_recovery_state(self):
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value):
                with self.assertRaises(concierge_recovery.RecoveryError):
                    concierge_recovery.create_package(
                        USER, CONCIERGE, {"metrics": {"value": value}}, SECRET
                    )

    def test_non_object_manifest_is_rejected_as_recovery_error(self):
        import io
        import json
        import os
        import zipfile

        salt = os.urandom(16)
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("manifest.json", json.dumps([]))
            archive.writestr("state.json", json.dumps({}))
        encrypted = concierge_recovery._derive_fernet_key(SECRET, salt).encrypt(buffer.getvalue())
        package = concierge_recovery.FORMAT_MAGIC + salt + encrypted
        with self.assertRaises(concierge_recovery.RecoveryError):
            concierge_recovery._decrypt_package(package, SECRET)


    def test_duplicate_archive_entries_are_rejected(self):
        import io
        import json
        import os
        import zipfile

        salt = os.urandom(16)
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("manifest.json", json.dumps({}))
            archive.writestr("state.json", json.dumps({}))
            archive.writestr("state.json", json.dumps({"unexpected": True}))
        encrypted = concierge_recovery._derive_fernet_key(SECRET, salt).encrypt(buffer.getvalue())
        package = concierge_recovery.FORMAT_MAGIC + salt + encrypted
        with self.assertRaises(concierge_recovery.RecoveryError):
            concierge_recovery._decrypt_package(package, SECRET)

if __name__ == "__main__":
    unittest.main()
