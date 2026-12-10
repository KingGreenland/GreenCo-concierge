import hashlib
import unittest
from contextlib import nullcontext
from unittest.mock import patch

import database


class FakeConnection:
    def __init__(self):
        self.calls = []
    def execute(self, sql, params=None):
        self.calls.append((sql, params))
        class Cursor:
            def fetchone(self):
                return {"artifact_id": "artifact-1", "data_sensitivity": "unknown"}
        return Cursor()


class ProgramArtifactSensitivityTests(unittest.TestCase):
    def valid_artifact(self, **overrides):
        source = "print('synthetic')\n"
        data = {
            "artifact_id": "artifact-1",
            "owner_email": "owner@example.test",
            "title": "Synthetic app",
            "language": "python",
            "filename": "main.py",
            "source_text": source,
            "source_sha256": hashlib.sha256(source.encode()).hexdigest(),
        }
        data.update(overrides)
        return data

    def test_artifact_defaults_to_unknown_and_persists_classification(self):
        connection = FakeConnection()
        with patch.object(database, "connection", return_value=nullcontext(connection)):
            result = database.create_program_artifact(self.valid_artifact())
        sql, params = connection.calls[0]
        self.assertIn("data_sensitivity", sql)
        self.assertEqual(params[-1], "unknown")
        self.assertEqual(result["data_sensitivity"], "unknown")

    def test_artifact_persists_explicit_public_classification(self):
        connection = FakeConnection()
        with patch.object(database, "connection", return_value=nullcontext(connection)):
            database.create_program_artifact(self.valid_artifact(data_sensitivity="public"))
        self.assertEqual(connection.calls[0][1][-1], "public")

    def test_invalid_artifact_classification_is_rejected_before_database_access(self):
        with patch.object(database, "connection") as connect:
            with self.assertRaisesRegex(ValueError, "data_sensitivity"):
                database.create_program_artifact(self.valid_artifact(data_sensitivity="trusted"))
        connect.assert_not_called()


if __name__ == "__main__":
    unittest.main()
