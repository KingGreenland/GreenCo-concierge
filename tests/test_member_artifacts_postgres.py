"""Disposable PostgreSQL tests for encrypted member artifact lifecycle."""
import hashlib
import os
import uuid
import unittest
from unittest.mock import patch

from cryptography.fernet import Fernet

import database
import member_accounts
import member_artifacts
import artifact_security


@unittest.skipUnless(database.database_url(), "DATABASE_URL is required for artifact integration tests")
class MemberArtifactPostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        member_accounts.initialize()
        member_artifacts.initialize()

    def setUp(self):
        self.member_a = str(uuid.uuid4())
        self.member_b = str(uuid.uuid4())
        self.key = Fernet.generate_key().decode()
        self.key_patch = patch.dict(os.environ, {"MEMBER_ARTIFACT_ENCRYPTION_KEY": self.key})
        self.key_patch.start()
        with database.connection() as conn:
            conn.execute("DELETE FROM member_artifacts")
            conn.execute("DELETE FROM member_accounts")
            conn.execute("""
                INSERT INTO member_accounts(member_id, email, password_hash, full_name)
                VALUES (%s,%s,%s,%s),(%s,%s,%s,%s)
            """, (
                self.member_a, f"{self.member_a}@example.test", "test-hash", "Synthetic A",
                self.member_b, f"{self.member_b}@example.test", "test-hash", "Synthetic B",
            ))

    def tearDown(self):
        self.key_patch.stop()

    def test_encrypted_upload_versions_and_download_integrity(self):
        content = b"synthetic private project file"
        with patch("artifact_security.scan_with_clamd", return_value="clean"):
            first = member_artifacts.create_artifact(
                self.member_a, "project-notes.txt", "text/plain", content
            )
            second = member_artifacts.create_artifact(
                self.member_a, "PROJECT-NOTES.txt", "text/plain", b"revision two"
            )
        self.assertEqual(first["version_number"], 1)
        self.assertEqual(second["version_number"], 2)
        self.assertEqual(len(member_artifacts.list_artifacts(self.member_a)), 2)
        self.assertEqual(member_artifacts.list_artifacts(self.member_b), [])
        audit = member_artifacts.list_artifact_events(self.member_a)
        self.assertEqual(sum(event["action"] == "uploaded" for event in audit), 2)
        self.assertEqual(member_artifacts.list_artifact_events(self.member_b), [])
        fetched = member_artifacts.get_artifact(self.member_a, first["artifact_id"])
        self.assertEqual(fetched["content"], content)
        self.assertEqual(fetched["metadata"]["sha256"], hashlib.sha256(content).hexdigest())
        with database.connection() as conn:
            stored = conn.execute(
                "SELECT encrypted_content FROM member_artifacts WHERE artifact_id=%s",
                (first["artifact_id"],),
            ).fetchone()["encrypted_content"]
        self.assertNotIn(content, bytes(stored))

    def test_member_cannot_read_or_delete_another_members_artifact(self):
        with patch("artifact_security.scan_with_clamd", return_value="clean"):
            artifact = member_artifacts.create_artifact(
                self.member_a, "private.txt", "text/plain", b"private"
            )
        self.assertIsNone(member_artifacts.get_artifact(self.member_b, artifact["artifact_id"]))
        self.assertIsNone(member_artifacts.delete_artifact(self.member_b, artifact["artifact_id"]))
        self.assertIsNotNone(member_artifacts.get_artifact(self.member_a, artifact["artifact_id"]))

    def test_scanner_outage_rejects_upload_without_persistence(self):
        with patch("artifact_security.scan_with_clamd", side_effect=artifact_security.ScannerUnavailable("offline")):
            with self.assertRaises(artifact_security.ScannerUnavailable):
                member_artifacts.create_artifact(
                    self.member_a, "blocked.txt", "text/plain", b"must not persist"
                )
        self.assertEqual(member_artifacts.list_artifacts(self.member_a), [])

    def test_per_member_file_count_quota_is_enforced(self):
        with patch("artifact_security.scan_with_clamd", return_value="clean"):
            with patch.object(member_artifacts, "MAX_ARTIFACTS_PER_MEMBER", 1):
                member_artifacts.create_artifact(
                    self.member_a, "first.txt", "text/plain", b"first"
                )
                with self.assertRaises(member_artifacts.MemberArtifactError):
                    member_artifacts.create_artifact(
                        self.member_a, "second.txt", "text/plain", b"second"
                    )
        self.assertEqual(len(member_artifacts.list_artifacts(self.member_a)), 1)

    def test_unclassified_binary_type_is_rejected_before_scanning(self):
        with patch("artifact_security.scan_with_clamd") as scanner:
            with self.assertRaises(member_artifacts.MemberArtifactError):
                member_artifacts.create_artifact(
                    self.member_a, "opaque.bin", "application/octet-stream", b"opaque"
                )
            scanner.assert_not_called()
        self.assertEqual(member_artifacts.list_artifacts(self.member_a), [])

    def test_missing_encryption_key_blocks_upload(self):
        with patch.dict(os.environ, {"MEMBER_ARTIFACT_ENCRYPTION_KEY": ""}):
            with self.assertRaises(member_artifacts.ArtifactEncryptionUnavailable):
                member_artifacts.create_artifact(
                    self.member_a, "blocked.txt", "text/plain", b"must not persist"
                )
        self.assertEqual(member_artifacts.list_artifacts(self.member_a), [])

    def test_corrupt_ciphertext_is_detected(self):
        with patch("artifact_security.scan_with_clamd", return_value="clean"):
            artifact = member_artifacts.create_artifact(
                self.member_a, "integrity.txt", "text/plain", b"original"
            )
        with database.connection() as conn:
            conn.execute(
                "UPDATE member_artifacts SET encrypted_content=%s WHERE artifact_id=%s",
                (b"corrupted", artifact["artifact_id"]),
            )
        with self.assertRaises(member_artifacts.ArtifactIntegrityError):
            member_artifacts.get_artifact(self.member_a, artifact["artifact_id"])

    def test_delete_removes_only_selected_version(self):
        with patch("artifact_security.scan_with_clamd", return_value="clean"):
            first = member_artifacts.create_artifact(
                self.member_a, "keep.txt", "text/plain", b"one"
            )
            second = member_artifacts.create_artifact(
                self.member_a, "keep.txt", "text/plain", b"two"
            )
        self.assertEqual(member_artifacts.delete_artifact(self.member_a, first["artifact_id"]), first["artifact_id"])
        self.assertIsNone(member_artifacts.get_artifact(self.member_a, first["artifact_id"]))
        self.assertEqual(member_artifacts.get_artifact(self.member_a, second["artifact_id"])["content"], b"two")
        audit = member_artifacts.list_artifact_events(self.member_a)
        self.assertEqual(sum(event["action"] == "deleted" for event in audit), 1)


if __name__ == "__main__":
    unittest.main()
