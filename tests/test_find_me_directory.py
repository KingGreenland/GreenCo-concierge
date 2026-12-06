import os
import unittest
from unittest.mock import patch

from find_me import directory


class FindMeConfigurationTests(unittest.TestCase):
    def test_unconfigured_directory_fails_closed_without_database_access(self):
        with patch.dict(os.environ, {
            "GREENCO_FIND_ME_DATABASE_URL": "",
            "GREENCO_FIND_ME_EXPECTED_DATABASE_ID": "",
            "GREENCO_FIND_ME_DATABASE_ID": "",
        }, clear=False):
            status = directory.configuration_status()
        self.assertFalse(status["configured"])
        self.assertEqual(status["status"], "not_configured")

    def test_shared_application_database_is_rejected(self):
        dsn = "postgresql://u:p@dpg-findme-123.ohio-postgres.render.com/findme"
        with patch.dict(os.environ, {
            "GREENCO_FIND_ME_DATABASE_URL": dsn,
            "GREENCO_FIND_ME_EXPECTED_DATABASE_ID": "dpg-findme-123",
            "GREENCO_FIND_ME_DATABASE_ID": "dpg-findme-123",
            "DATABASE_URL": "postgresql://u:p@dpg-findme-123.ohio-postgres.render.com/app",
        }, clear=False):
            with self.assertRaisesRegex(directory.FindMeError, "separate database resource"):
                directory._database_config()

    def test_resource_id_must_match_database_host(self):
        with patch.dict(os.environ, {
            "GREENCO_FIND_ME_DATABASE_URL": "postgresql://u:p@dpg-other.ohio-postgres.render.com/findme",
            "GREENCO_FIND_ME_EXPECTED_DATABASE_ID": "dpg-findme-123",
            "GREENCO_FIND_ME_DATABASE_ID": "dpg-findme-123",
            "DATABASE_URL": "postgresql://u:p@dpg-app.ohio-postgres.render.com/app",
        }, clear=False):
            with self.assertRaisesRegex(directory.FindMeError, "does not prove"):
                directory._database_config()

    def test_protected_shared_resource_is_rejected(self):
        with patch.dict(os.environ, {
            "GREENCO_FIND_ME_DATABASE_URL": "postgresql://u:p@dpg-dc8464h5efls73a8u210-a.ohio-postgres.render.com/findme",
            "GREENCO_FIND_ME_EXPECTED_DATABASE_ID": "dpg-dc8464h5efls73a8u210-a",
            "GREENCO_FIND_ME_DATABASE_ID": "dpg-dc8464h5efls73a8u210-a",
            "DATABASE_URL": "postgresql://u:p@dpg-app.ohio-postgres.render.com/app",
        }, clear=False):
            with self.assertRaisesRegex(directory.FindMeError, "Protected shared"):
                directory._database_config()


if __name__ == "__main__":
    unittest.main()
