import os
import unittest
from unittest.mock import patch

import greenco_database_identity
import component_autoconnect


class FakeCursor:
    def __init__(self, row):
        self.row = row

    def fetchone(self):
        return self.row


class FakeConnection:
    def __init__(self, database_name):
        self.database_name = database_name
        self.executed = []
        self.closed = False

    def execute(self, sql):
        self.executed.append(sql)
        return FakeCursor({"database_name": self.database_name})

    def close(self):
        self.closed = True


class CloneDatabaseIdentityTests(unittest.TestCase):
    def _clone_env(self, database_name="greenco_concierge_clone_db"):
        return {
            "RENDER_SERVICE_ID": "",
            "GREENCO_CLONE_INTERNAL_MODE": "true",
            "GREENCO_CLONE_ID": "greenco-concierge-evolution-test",
            "GREENCO_CLONE_MATRIX_ISOLATED": "true",
            "GREENCO_CLONE_DATABASE_NAME": database_name,
        }

    def test_clone_connection_is_verified_against_current_database_before_use(self):
        connection = FakeConnection("greenco_concierge_clone_db")
        with patch.dict(os.environ, self._clone_env()):
            actual = greenco_database_identity.verify_clone_database_connection(connection)
        self.assertEqual(actual, "greenco_concierge_clone_db")
        self.assertEqual(len(connection.executed), 1)
        self.assertIn("current_database()", connection.executed[0])
        self.assertFalse(connection.closed)

    def test_wrong_database_name_closes_connection_before_application_queries(self):
        connection = FakeConnection("greenco_concierge_db")
        with patch.dict(os.environ, self._clone_env()):
            with self.assertRaisesRegex(RuntimeError, "database identity mismatch"):
                greenco_database_identity.verify_clone_database_connection(connection)
        self.assertTrue(connection.closed)
        self.assertEqual(len(connection.executed), 1)

    def test_isolation_flag_without_expected_database_name_fails_closed(self):
        connection = FakeConnection("greenco_concierge_clone_db")
        with patch.dict(os.environ, self._clone_env(database_name="")):
            with self.assertRaisesRegex(RuntimeError, "GREENCO_CLONE_DATABASE_NAME is required"):
                greenco_database_identity.verify_clone_database_connection(connection)
        self.assertFalse(connection.executed)
        self.assertFalse(connection.closed)

    def test_wrong_database_identity_is_not_retried_by_managed_connector(self):
        connection = FakeConnection("greenco_concierge_db")
        with patch.dict(os.environ, self._clone_env()), \
             patch.object(component_autoconnect.DATABASE_RECONNECT, "connector", return_value=connection) as connector:
            with self.assertRaises(greenco_database_identity.CloneDatabaseIdentityError):
                component_autoconnect.DATABASE_RECONNECT.connect(
                    "postgresql://not-used.invalid/clone"
                )
        connector.assert_called_once()
        self.assertTrue(connection.closed)

    def test_direct_complaint_connector_rejects_wrong_clone_database(self):
        import complaint_reporting
        connection = FakeConnection("greenco_concierge_db")
        with patch.dict(os.environ, self._clone_env()), \
             patch.object(complaint_reporting.psycopg, "connect", return_value=connection) as connect:
            with self.assertRaises(greenco_database_identity.CloneDatabaseIdentityError):
                complaint_reporting._db()
        connect.assert_called_once()
        self.assertTrue(connection.closed)

    def test_master_service_override_never_runs_clone_database_identity_probe(self):
        connection = FakeConnection("greenco_concierge_db")
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": "srv-dc83l9tg1s2s738k9cfg",
            "GREENCO_CLONE_INTERNAL_MODE": "true",
            "GREENCO_CLONE_ID": "greenco-concierge-evolution-test",
            "GREENCO_CLONE_MATRIX_ISOLATED": "true",
            "GREENCO_CLONE_DATABASE_NAME": "greenco_concierge_clone_db",
        }):
            self.assertIsNone(greenco_database_identity.verify_clone_database_connection(connection))
        self.assertFalse(connection.executed)
        self.assertFalse(connection.closed)


if __name__ == "__main__":
    unittest.main()
