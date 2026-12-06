import os
import unittest
from unittest.mock import patch

import database


class DevelopmentDatabaseIsolationTests(unittest.TestCase):
    def setUp(self):
        self.base = {
            "GREENCO_DEV_DATABASE_ISOLATED_REQUIRED": "true",
            "GREENCO_DEV_DATABASE_EXPECTED_ID": "dpg-safe-matrix-123",
            "GREENCO_DEV_DATABASE_FORBIDDEN_ID": "dpg-dc8464h5efls73a8u210-a",
            "DATABASE_URL": (
                "postgresql://matrix_user:secret@"
                "dpg-safe-matrix-123.ohio-postgres.render.com/greenco_matrix_dev"
            ),
        }

    def test_approved_isolated_database_is_accepted(self):
        with patch.dict(os.environ, self.base, clear=False):
            self.assertTrue(database.validate_development_database_isolation())

    def test_missing_expected_resource_id_fails_closed(self):
        env = dict(self.base)
        env["GREENCO_DEV_DATABASE_EXPECTED_ID"] = ""
        with patch.dict(os.environ, env, clear=False):
            with self.assertRaisesRegex(RuntimeError, "expected database ID"):
                database.validate_development_database_isolation()

    def test_unexpected_database_host_fails_closed(self):
        env = dict(self.base)
        env["DATABASE_URL"] = (
            "postgresql://matrix_user:secret@"
            "dpg-other-instance.ohio-postgres.render.com/greenco_matrix_dev"
        )
        with patch.dict(os.environ, env, clear=False):
            with self.assertRaisesRegex(RuntimeError, "does not match"):
                database.validate_development_database_isolation()

    def test_protected_shared_instance_is_rejected(self):
        env = dict(self.base)
        env["GREENCO_DEV_DATABASE_EXPECTED_ID"] = "dpg-dc8464h5efls73a8u210-a"
        env["DATABASE_URL"] = (
            "postgresql://matrix_user:secret@"
            "dpg-dc8464h5efls73a8u210-a.ohio-postgres.render.com/greenco_matrix_dev"
        )
        with patch.dict(os.environ, env, clear=False):
            with self.assertRaisesRegex(RuntimeError, "protected shared database instance"):
                database.validate_development_database_isolation()

    def test_protected_database_name_is_rejected(self):
        env = dict(self.base)
        env["DATABASE_URL"] = (
            "postgresql://matrix_user:secret@"
            "dpg-safe-matrix-123.ohio-postgres.render.com/greenco_concierge_db"
        )
        with patch.dict(os.environ, env, clear=False):
            with self.assertRaisesRegex(RuntimeError, "protected shared database name"):
                database.validate_development_database_isolation()

    def test_guard_is_inactive_when_not_required(self):
        env = dict(self.base)
        env["GREENCO_DEV_DATABASE_ISOLATED_REQUIRED"] = "false"
        with patch.dict(os.environ, env, clear=False):
            self.assertTrue(database.validate_development_database_isolation())


if __name__ == "__main__":
    unittest.main()
