"""Disposable PostgreSQL acceptance for program-artifact sensitivity metadata."""
import hashlib
import os
import unittest
import uuid
from urllib.parse import urlsplit
from unittest.mock import patch

import database


@unittest.skipUnless(os.environ.get("DATABASE_URL"), "DATABASE_URL is required for PostgreSQL acceptance")
class ProgramArtifactSensitivityPostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        parts = urlsplit(os.environ["DATABASE_URL"])
        cls.env_patch = patch.dict(os.environ, {
            "RENDER_SERVICE_ID": database.CLONE_SERVICE_ID,
            "GREENCO_CLONE_DB_ISOLATED": "true",
            "GREENCO_CLONE_DATABASE_NAME": (parts.path or "").lstrip("/"),
            "GREENCO_CLONE_DATABASE_HOST": parts.hostname or "",
        }, clear=False)
        cls.env_patch.start()
        database.initialize()

    @classmethod
    def tearDownClass(cls):
        cls.env_patch.stop()

    def test_new_artifact_classification_round_trips_and_legacy_default_is_unknown(self):
        artifact_ids = [str(uuid.uuid4()), str(uuid.uuid4())]
        try:
            public_source = "print('public')\n"
            public = database.create_program_artifact({
                "artifact_id": artifact_ids[0], "owner_email": "synthetic-owner@example.test",
                "title": "Synthetic public artifact", "language": "python", "filename": "public.py",
                "source_text": public_source,
                "source_sha256": hashlib.sha256(public_source.encode()).hexdigest(),
                "data_sensitivity": "public",
            })
            legacy_source = "print('unknown')\n"
            legacy = database.create_program_artifact({
                "artifact_id": artifact_ids[1], "owner_email": "synthetic-owner@example.test",
                "title": "Legacy unknown artifact", "language": "python", "filename": "legacy.py",
                "source_text": legacy_source,
                "source_sha256": hashlib.sha256(legacy_source.encode()).hexdigest(),
            })
            self.assertEqual(public["data_sensitivity"], "public")
            self.assertEqual(legacy["data_sensitivity"], "unknown")
            fetched = database.get_program_artifact(artifact_ids[1], "synthetic-owner@example.test")
            self.assertEqual(fetched["data_sensitivity"], "unknown")
        finally:
            with database.connection() as conn:
                conn.execute("DELETE FROM program_artifacts WHERE artifact_id = ANY(%s)", (artifact_ids,))


if __name__ == "__main__":
    unittest.main()
