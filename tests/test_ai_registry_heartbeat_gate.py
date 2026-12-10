import os
import unittest
from unittest.mock import patch

import greenco_ai_registry


CLONE_SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"


class FakeDatabase:
    CLONE_SERVICE_ID = CLONE_SERVICE_ID

    def __init__(self, writes_enabled):
        self.writes_enabled = writes_enabled

    def database_writes_enabled(self):
        return self.writes_enabled


class FakeThread:
    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.started = False

    def start(self):
        self.started = True


class CloneHeartbeatGateTests(unittest.TestCase):
    def test_clone_heartbeat_is_deferred_when_database_write_gate_is_closed(self):
        with (
            patch.dict(os.environ, {"RENDER_SERVICE_ID": CLONE_SERVICE_ID}),
            patch.object(greenco_ai_registry, "_database", return_value=FakeDatabase(False)),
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
        thread_factory.assert_not_called()

    def test_clone_heartbeat_starts_when_database_write_gate_is_open(self):
        fake_thread = FakeThread()
        with (
            patch.dict(os.environ, {"RENDER_SERVICE_ID": CLONE_SERVICE_ID}),
            patch.object(greenco_ai_registry, "_database", return_value=FakeDatabase(True)),
            patch.object(greenco_ai_registry.threading, "Thread", return_value=fake_thread) as thread_factory,
        ):
            result = greenco_ai_registry.start_presence_heartbeat(
                "greenco-concierge-evolution-test",
                service_id=CLONE_SERVICE_ID,
                current_location="test",
                interval_seconds=60,
            )

        self.assertTrue(result["started"])
        self.assertEqual(result["ai_id"], "greenco-concierge-evolution-test")
        thread_factory.assert_called_once()
        self.assertTrue(fake_thread.started)


if __name__ == "__main__":
    unittest.main()
