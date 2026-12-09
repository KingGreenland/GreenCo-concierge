import os
import unittest
from unittest.mock import patch

import internal_test_database


class InternalDatabaseIsolationTests(unittest.TestCase):
    def test_database_probe_does_not_connect_before_clone_isolation(self):
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": "",
            "GREENCO_CLONE_INTERNAL_MODE": "true",
            "GREENCO_CLONE_ID": "greenco-concierge-evolution-test",
            "GREENCO_CLONE_MATRIX_ISOLATED": "false",
        }), patch("database.database_url") as database_url, patch("database.connection") as connection:
            result = internal_test_database.run_read_only_acceptance(
                owner_approved=True,
                service_id="greenco-concierge-evolution-test",
            )
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["reason"], "clone_database_isolation_not_verified")
        self.assertFalse(result["database_queries_performed"])
        self.assertFalse(result["writes_performed"])
        database_url.assert_not_called()
        connection.assert_not_called()


if __name__ == "__main__":
    unittest.main()
