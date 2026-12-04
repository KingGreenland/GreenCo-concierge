import base64
import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import scripts.postgres_backup as backup_tool


class PostgresBackupTests(unittest.TestCase):
    def setUp(self):
        self.key = base64.urlsafe_b64encode(b"k" * 32).decode("ascii")

    def _make_backup_file(self, path, source_database="source_db"):
        archive = b"fake-postgres-custom-archive"
        manifest = json.dumps({
            "format": "greenco-postgres-custom",
            "version": 1,
            "source_database": source_database,
            "created_at": "2026-12-04T00:00:00+00:00",
            "archive_size": len(archive),
            "archive_sha256": hashlib.sha256(archive).hexdigest(),
        }, separators=(",", ":")).encode()
        with tempfile.TemporaryDirectory() as temp:
            payload = Path(temp) / "payload"
            payload.write_bytes(len(manifest).to_bytes(4, "big") + manifest + archive)
            backup_tool._encrypt(payload, path, b"k" * 32)

    def test_encrypted_backup_round_trip_and_authentication(self):
        with tempfile.TemporaryDirectory() as temp:
            plain = Path(temp) / "plain"
            encrypted = Path(temp) / "backup.gcbak"
            recovered = Path(temp) / "recovered"
            plain.write_bytes(b"database contents for test")
            backup_tool._encrypt(plain, encrypted, b"k" * 32)
            self.assertTrue(encrypted.read_bytes().startswith(backup_tool.MAGIC))
            backup_tool._decrypt(encrypted, recovered, b"k" * 32)
            self.assertEqual(recovered.read_bytes(), plain.read_bytes())
            tampered = bytearray(encrypted.read_bytes())
            tampered[-20] ^= 1
            encrypted.write_bytes(tampered)
            with self.assertRaises(backup_tool.BackupError):
                backup_tool._decrypt(encrypted, Path(temp) / "bad", b"k" * 32)

    def test_backup_runs_custom_dump_and_archive_verification(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "greenco.gcbak"

            def fake_run(command, **kwargs):
                if command[0].endswith("pg_dump"):
                    dump_path = Path(command[command.index("--file") + 1])
                    dump_path.write_bytes(b"fake-postgres-custom-archive")
                return SimpleNamespace(returncode=0, stderr=b"")

            with patch.dict(os.environ, {
                "DATABASE_URL": "postgresql://dbuser:dbpass@db.example:5432/source_db",
                "BACKUP_ENCRYPTION_KEY": self.key,
            }, clear=True), patch.object(backup_tool.shutil, "which", side_effect=lambda name: "/usr/bin/" + name), patch.object(backup_tool.subprocess, "run", side_effect=fake_run):
                result = backup_tool.backup(output)

            self.assertTrue(output.exists())
            self.assertTrue(result["encrypted"])
            self.assertEqual(result["source_database"], "source_db")
            self.assertEqual(result["archive_size"], len(b"fake-postgres-custom-archive"))
            self.assertNotIn(b"fake-postgres-custom-archive", output.read_bytes())

    def test_restore_requires_non_production_confirmation_and_never_cleans_target(self):
        with tempfile.TemporaryDirectory() as temp:
            encrypted = Path(temp) / "greenco.gcbak"
            self._make_backup_file(encrypted)
            commands = []

            def fake_run(command, **kwargs):
                commands.append(command)
                return SimpleNamespace(returncode=0, stderr=b"")

            env = {
                "BACKUP_ENCRYPTION_KEY": self.key,
                "DATABASE_URL": "postgresql://dbuser:dbpass@db.example:5432/source_db",
                "RESTORE_DATABASE_URL": "postgresql://restore:restorepass@db.example:5432/restore_db",
                "RESTORE_TARGET_LABEL": "non-production",
                "RESTORE_TARGET_CONFIRMATION": backup_tool.RESTORE_CONFIRMATION,
            }
            with patch.dict(os.environ, env, clear=True), patch.object(backup_tool.shutil, "which", return_value="/usr/bin/pg_restore"), patch.object(backup_tool.subprocess, "run", side_effect=fake_run):
                result = backup_tool.restore(encrypted)

            self.assertTrue(result["restored"])
            restore_command = commands[-1]
            self.assertIn("--single-transaction", restore_command)
            self.assertNotIn("--clean", restore_command)

    def test_restore_rejects_same_source_database(self):
        with tempfile.TemporaryDirectory() as temp:
            encrypted = Path(temp) / "greenco.gcbak"
            self._make_backup_file(encrypted)
            env = {
                "BACKUP_ENCRYPTION_KEY": self.key,
                "DATABASE_URL": "postgresql://dbuser:dbpass@db.example:5432/source_db",
                "RESTORE_DATABASE_URL": "postgresql://dbuser:dbpass@db.example:5432/source_db",
                "RESTORE_TARGET_LABEL": "non-production",
                "RESTORE_TARGET_CONFIRMATION": backup_tool.RESTORE_CONFIRMATION,
            }
            with patch.dict(os.environ, env, clear=True):
                with self.assertRaises(backup_tool.BackupError):
                    backup_tool.restore(encrypted)


if __name__ == "__main__":
    unittest.main()
