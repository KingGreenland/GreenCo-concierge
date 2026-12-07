import unittest
from types import SimpleNamespace
from unittest.mock import patch

import component_autoconnect as auto


class FakeConnection:
    def __init__(self):
        self.closed = False
        self.queries = []
    def execute(self, sql, params=None):
        self.queries.append((sql, params))
        return True
    def close(self):
        self.closed = True
    def __enter__(self):
        return self
    def __exit__(self, *args):
        self.close()


class AutoConnectTests(unittest.TestCase):
    def test_recovery_telemetry_uses_internal_instance_identity(self):
        import os
        with patch.dict(os.environ, {"GREENCO_INSTANCE_ID": "internal-recovery"}, clear=True):
            event = auto.DATABASE_RECONNECT._event("connected")
        self.assertEqual(event["service_id"], "internal-recovery")
        self.assertNotIn("RENDER_SERVICE_ID", os.environ)

    def test_database_retries_then_records_verified_endpoint_without_secret(self):
        attempts = []
        conn = FakeConnection()
        def connector(url, **kwargs):
            attempts.append(url)
            if len(attempts) < 3:
                raise OSError("private host not reachable")
            return conn
        controller = auto.DatabaseReconnectController(connector=connector, sleeper=lambda _: None, delays=(0, 0))
        url = "postgresql://user:password@db.internal:5432/greenco"
        result = controller.connect(url)
        self.assertIs(result, conn)
        status = controller.status(url)
        self.assertEqual(len(attempts), 3)
        self.assertTrue(status["configured_endpoint_matches_last_good"])
        self.assertFalse(status["secret_persisted"])
        self.assertNotIn("password", str(status))
        self.assertEqual(status["state"], "connected_previously")

    def test_never_connects_without_current_secret_source(self):
        controller = auto.DatabaseReconnectController(connector=lambda *a, **k: self.fail("must not connect"))
        with self.assertRaises(RuntimeError):
            controller.connect("")
        self.assertEqual(controller.status("")["last_failure_category"], "database_url_missing")

    def test_last_good_is_identity_only_and_does_not_fallback(self):
        attempts = []
        def connector(url, **kwargs):
            attempts.append(url)
            if "new-host" in url:
                raise OSError("unavailable")
            return FakeConnection()
        controller = auto.DatabaseReconnectController(connector=connector, sleeper=lambda _: None, delays=())
        old = "postgresql://u:secret@old-host/db"
        new = "postgresql://u:secret@new-host/db"
        controller.connect(old)
        with self.assertRaises(OSError):
            controller.connect(new)
        self.assertEqual(attempts, [old, new])
        self.assertFalse(controller.status(new)["configured_endpoint_matches_last_good"])

    def test_discovery_reports_capabilities_without_autoconnect(self):
        module = SimpleNamespace(self_report=lambda: {}, ping=lambda: True)
        result = auto.discover_components(["safe_module"], {"safe_module": module})
        self.assertEqual(len(result), 1)
        self.assertTrue(result[0]["has_self_report"])
        self.assertTrue(result[0]["has_health_check"])
        self.assertFalse(result[0]["autoconnect_opt_in"])

    def test_only_explicitly_opted_in_components_are_connected(self):
        called = []
        opted = SimpleNamespace(GREENCO_AUTOCONNECT_ENABLED=True, autoconnect=lambda: called.append("yes") or "ok")
        not_opted = SimpleNamespace(autoconnect=lambda: called.append("no") or "bad")
        result = auto.connect_opted_in_components(["opted", "not_opted"], {"opted": opted, "not_opted": not_opted})
        self.assertEqual(called, ["yes"])
        self.assertEqual(result[0]["connection_state"], "connected")

    def test_connection_history_is_persisted_to_matrix_log(self):
        conn = FakeConnection()
        controller = auto.DatabaseReconnectController(connector=lambda *a, **k: conn, delays=())
        controller.connect("postgresql://u:secret@db.internal/matrix")
        sql = "\\n".join(item[0] for item in conn.queries)
        self.assertIn("greenco_network_connection_log", sql)
        self.assertIn("INSERT INTO greenco_network_connection_log", sql)
        status = controller.status("postgresql://u:secret@db.internal/matrix")
        self.assertEqual(status["history_store"], "greenco_network_connection_log")
        self.assertEqual(status["pending_history_events"], 0)

    def test_failed_attempt_is_queued_and_flushed_after_reconnect(self):
        attempts = []
        conn = FakeConnection()
        def connector(url, **kwargs):
            attempts.append(url)
            if len(attempts) == 1:
                raise OSError("database unavailable")
            return conn
        controller = auto.DatabaseReconnectController(connector=connector, sleeper=lambda _: None, delays=())
        with self.assertRaises(OSError):
            controller.connect("postgresql://u:p@db.internal/matrix")
        self.assertEqual(controller.status("postgresql://u:p@db.internal/matrix")["pending_history_events"], 1)
        controller.connect("postgresql://u:p@db.internal/matrix")
        inserts = [params for sql, params in conn.queries if "INSERT INTO greenco_network_connection_log" in sql]
        self.assertEqual(len(inserts), 2)
        self.assertEqual({row[2] for row in inserts}, {"retry_required", "connected"})

    def test_database_connection_context_closes_connection(self):
        conn = FakeConnection()
        controller = auto.DatabaseReconnectController(connector=lambda *a, **k: conn)
        with patch.object(auto, "DATABASE_RECONNECT", controller):
            with auto.database_connection("postgresql://u:p@db.internal/db") as active:
                self.assertIs(active, conn)
        self.assertTrue(conn.closed)


if __name__ == "__main__":
    unittest.main()
