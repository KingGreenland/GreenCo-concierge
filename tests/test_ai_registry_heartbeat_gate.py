import os
import unittest
from unittest.mock import patch

import greenco_ai_registry


CLONE_SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"


class FakeDatabase:
    CLONE_SERVICE_ID = CLONE_SERVICE_ID

    def __init__(self, writes_enabled, ping_result=True):
        self.writes_enabled = writes_enabled
        self.ping_result = ping_result
        self.ping_calls = 0

    def database_writes_enabled(self):
        return self.writes_enabled

    def ping(self):
        self.ping_calls += 1
        return self.ping_result


class FakeThread:
    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.started = False

    def start(self):
        self.started = True


class CloneHeartbeatGateTests(unittest.TestCase):
    def test_clone_heartbeat_is_deferred_when_database_write_gate_is_closed(self):
        database = FakeDatabase(False)
        with (
            patch.dict(os.environ, {"RENDER_SERVICE_ID": CLONE_SERVICE_ID}),
            patch.object(greenco_ai_registry, "_database", return_value=database),
            patch.object(greenco_ai_registry.threading, "Thread") as thread_factory,
        ):
            result = greenco_ai_registry.start_presence_heartbeat(
                "greenco-concierge-evolution-test",
                service_id=CLONE_SERVICE_ID,
                current_location="test",
                interval_seconds=60,
            )

        self.assertFalse(result["started"])
        self.assertEqual(result["reason"], "clone_database_write_gate_closed")
        self.assertEqual(database.ping_calls, 0)
        thread_factory.assert_not_called()

    def test_clone_heartbeat_is_deferred_when_database_ping_fails(self):
        database = FakeDatabase(True, ping_result=False)
        with (
            patch.dict(os.environ, {"RENDER_SERVICE_ID": CLONE_SERVICE_ID}),
            patch.object(greenco_ai_registry, "_database", return_value=database),
            patch.object(greenco_ai_registry.threading, "Thread") as thread_factory,
        ):
            result = greenco_ai_registry.start_presence_heartbeat(
                "greenco-concierge-evolution-test",
                service_id=CLONE_SERVICE_ID,
                current_location="test",
                interval_seconds=60,
            )

        self.assertFalse(result["started"])
        self.assertEqual(result["reason"], "clone_database_connection_not_verified")
        self.assertEqual(database.ping_calls, 1)
        thread_factory.assert_not_called()

    def test_clone_heartbeat_starts_when_database_write_gate_and_ping_pass(self):
        fake_thread = FakeThread()
        database = FakeDatabase(True, ping_result=True)
        with (
            patch.dict(os.environ, {"RENDER_SERVICE_ID": CLONE_SERVICE_ID}),
            patch.object(greenco_ai_registry, "_database", return_value=database),
            patch.object(greenco_ai_registry.threading, "Thread", return_value=fake_thread) as thread_factory,
        ):
            result = greenco_ai_registry.start_presence_heartbeat(
                "greenco-concierge-evolution-test",
                service_id=CLONE_SERVICE_ID,
                current_location="test",
                interval_seconds=60,
            )

        self.assertTrue(result["started"])
        self.assertEqual(database.ping_calls, 1)
        self.assertEqual(result["ai_id"], "greenco-concierge-evolution-test")
        thread_factory.assert_called_once()
        self.assertTrue(fake_thread.started)


    def test_registry_registration_defers_with_explicit_closed_gate_reason(self):
        database = FakeDatabase(False)
        item = {
            "ai_id": "greenco-concierge-evolution-test",
            "name": "Clone Concierge",
            "role": "Isolated Clone Concierge",
            "working_as": "Development concierge",
        }
        with (
            patch.dict(os.environ, {"RENDER_SERVICE_ID": CLONE_SERVICE_ID}),
            patch.object(greenco_ai_registry, "_database", return_value=database),
        ):
            with self.assertRaises(greenco_ai_registry.AIRegistryError) as raised:
                greenco_ai_registry.register_ai(item)

        self.assertEqual(str(raised.exception), "clone_database_write_gate_closed")
        self.assertEqual(greenco_ai_registry.safe_error_code(raised.exception),
                         "clone_database_write_gate_closed")

    def test_self_report_defers_with_explicit_closed_gate_reason(self):
        database = FakeDatabase(False)
        report = {
            "operational_state": "idle",
            "evolution_state": "new",
            "implementation_state": "partially_functional",
            "current_location": "Clone runtime",
            "current_activity": "Awaiting database verification",
            "working_as": "Isolated development concierge",
        }
        with (
            patch.dict(os.environ, {"RENDER_SERVICE_ID": CLONE_SERVICE_ID}),
            patch.object(greenco_ai_registry, "_database", return_value=database),
        ):
            with self.assertRaises(greenco_ai_registry.AIRegistryError) as raised:
                greenco_ai_registry.report_self_status(
                    "greenco-concierge-evolution-test", report
                )

        self.assertEqual(str(raised.exception), "clone_database_write_gate_closed")
        self.assertEqual(greenco_ai_registry.safe_error_code(raised.exception),
                         "clone_database_write_gate_closed")


if __name__ == "__main__":
    unittest.main()
