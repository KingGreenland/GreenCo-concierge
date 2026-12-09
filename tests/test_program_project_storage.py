import unittest
from contextlib import contextmanager
from unittest.mock import patch

import program_creation_workbench
import program_project_storage as storage


class _Cursor:
    def __init__(self, row):
        self.row = row

    def fetchone(self):
        return self.row

    def fetchall(self):
        return [self.row]


class _Connection:
    def __init__(self, calls):
        self.calls = calls

    def execute(self, query, params=None):
        self.calls.append((query, params))
        return _Cursor({"artifact_id": "12345678-1234-1234-1234-123456789abc"})


class ProgramProjectStorageTests(unittest.TestCase):
    def setUp(self):
        self.files = {
            "main.py": "def run():\n    return 'ok'\n",
            "tests/test_main.py": "def test_placeholder():\n    assert True\n",
        }
        self.manifest = program_creation_workbench.create_version_manifest(
            project_id="stored-project", title="Stored project", version="0.1.0", files=self.files,
        )
        self.data = {
            "artifact_id": "12345678-1234-1234-1234-123456789abc",
            "owner_email": "owner@example.test",
            "project_id": "stored-project",
            "title": "Stored project",
            "version": "0.1.0",
            "parent_version": None,
            "manifest": self.manifest,
            "files": self.files,
            "source_sha256": storage._validate_files(self.files)[1],
        }

    def test_file_digest_is_stable_and_order_independent(self):
        reordered = dict(reversed(list(self.files.items())))
        self.assertEqual(storage._validate_files(self.files)[1], storage._validate_files(reordered)[1])

    def test_path_traversal_is_rejected(self):
        with self.assertRaises(storage.ProjectStorageError):
            storage._validate_files({"../outside.py": "print('bad')\n"})

    def test_invalid_unicode_is_rejected(self):
        with self.assertRaises(storage.ProjectStorageError):
            storage._validate_files({"main.py": "print('\ud800')\n"})

    def test_manifest_checksum_mismatch_is_rejected_before_database_write(self):
        data = dict(self.data)
        data["source_sha256"] = "0" * 64
        with patch.object(storage.database, "connection") as connection:
            with self.assertRaises(storage.ProjectStorageError):
                storage.create_project_version(data)
        connection.assert_not_called()

    def test_manifest_project_identity_mismatch_is_rejected(self):
        data = dict(self.data)
        data["project_id"] = "other-project"
        with patch.object(storage.database, "connection") as connection:
            with self.assertRaises(storage.ProjectStorageError):
                storage.create_project_version(data)
        connection.assert_not_called()

    def test_create_project_version_persists_complete_owner_scoped_record(self):
        calls = []
        connection = _Connection(calls)
        @contextmanager
        def fake_connection():
            yield connection
        with patch.object(storage.database, "connection", fake_connection):
            result = storage.create_project_version(self.data)
        self.assertEqual(result["artifact_id"], self.data["artifact_id"])
        self.assertEqual(len(calls), 1)
        self.assertIn("UNIQUE(owner_email, project_id, version)", calls[0][0])
        self.assertIn("owner_email", calls[0][0])
        self.assertEqual(calls[0][1][1], "owner@example.test")

    def test_storage_schema_is_additive_and_expiring(self):
        calls = []
        connection = _Connection(calls)
        @contextmanager
        def fake_connection():
            yield connection
        with patch.object(storage.database, "connection", fake_connection):
            storage.ensure_schema()
        self.assertEqual(len(calls), 3)
        self.assertTrue(any("expires_at" in query for query, _ in calls))
        self.assertTrue(any("program_project_versions_owner_idx" in query for query, _ in calls))


if __name__ == "__main__":
    unittest.main()
