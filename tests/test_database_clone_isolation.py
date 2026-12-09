import os
import unittest
from unittest.mock import patch

import database


class CentralCloneDatabaseIsolationTests(unittest.TestCase):
    def _clone_environment(self, isolated):
        return {
            "RENDER_SERVICE_ID": "",
            "GREENCO_CLONE_INTERNAL_MODE": "true",
            "GREENCO_CLONE_ID": "greenco-concierge-evolution-test",
            "GREENCO_CLONE_MATRIX_ISOLATED": "true" if isolated else "false",
            "GREENCO_CLONE_DATABASE_NAME": "greenco_concierge_clone_db",
            "DATABASE_URL": "postgresql://not-used.invalid/clone",
        }

    def test_every_database_connection_is_blocked_before_clone_isolation(self):
        with patch.dict(os.environ, self._clone_environment(False)), \
             patch.object(database.component_autoconnect, "database_connection") as write_connection, \
             patch.object(database.psycopg, "connect") as read_connection:
            with self.assertRaisesRegex(RuntimeError, "all database connections are blocked"):
                with database.connection():
                    pass
            with self.assertRaisesRegex(RuntimeError, "all database connections are blocked"):
                with database.read_only_connection():
                    pass
        write_connection.assert_not_called()
        read_connection.assert_not_called()

    def test_direct_managed_connector_is_also_blocked_before_clone_isolation(self):
        with patch.dict(os.environ, self._clone_environment(False)), \
             patch.object(database.component_autoconnect.DATABASE_RECONNECT, "connector") as connector:
            with self.assertRaisesRegex(RuntimeError, "managed database connections are blocked"):
                database.component_autoconnect.DATABASE_RECONNECT.connect(
                    "postgresql://not-used.invalid/clone"
                )
        connector.assert_not_called()

    def test_direct_complaint_connector_is_blocked_before_clone_isolation(self):
        import complaint_reporting
        with patch.dict(os.environ, self._clone_environment(False)), \
             patch.object(complaint_reporting.psycopg, "connect") as connect:
            with self.assertRaisesRegex(RuntimeError, "all database connections are blocked"):
                complaint_reporting._db()
        connect.assert_not_called()

    def test_master_service_identity_is_not_misclassified_as_clone(self):
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": "srv-dc83l9tg1s2s738k9cfg",
            "GREENCO_CLONE_INTERNAL_MODE": "true",
            "GREENCO_CLONE_ID": "greenco-concierge-evolution-test",
            "GREENCO_CLONE_MATRIX_ISOLATED": "false",
        }):
            database._require_clone_database_isolation()


if __name__ == "__main__":
    unittest.main()
