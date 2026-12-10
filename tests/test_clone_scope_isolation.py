import inspect
import unittest
from unittest.mock import patch

import app


class CloneScopeIsolationTests(unittest.TestCase):
    def test_clone_agent_maps_exclude_master_bound_control_roles(self):
        excluded = {"greenco-master-control", "greenco-coordination-ai", "greenco-master-concierge"}
        self.assertTrue(excluded.isdisjoint(app.CLONE_AGENT_MODULES))
        self.assertTrue(excluded.isdisjoint(app.CLONE_AGENT_TEST_COMPONENTS))
        self.assertTrue(excluded.isdisjoint(app.CLONE_OPERATING_LOG_IDS))
        self.assertEqual(set(app.CLONE_AGENT_MODULES), set(app.CLONE_AGENT_TEST_COMPONENTS))

    def test_clone_log_inventory_reads_only_allowlisted_clone_streams(self):
        expected = {
            app._clone_operating_log_storage_id(item)
            for item in app.CLONE_OPERATING_LOG_IDS
        }
        calls = []

        def read_events(system_id, *, limit):
            calls.append(system_id)
            return []

        with patch.object(app.operational_log, "read_events", side_effect=read_events), \
             patch.object(app.operational_log, "list_systems",
                          side_effect=AssertionError("global inventory is forbidden")):
            inventory = app._clone_operating_log_inventory()

        self.assertEqual({row["system_id"] for row in inventory}, expected)
        self.assertEqual(set(calls), expected)
        self.assertTrue(all(row["event_count"] is None for row in inventory))
        self.assertTrue({
            "greenco-master-control", "greenco-coordination-ai",
            "greenco-master-concierge", "greenco-master-control-clone",
            "greenco-coordination-ai-clone", "greenco-master-concierge-clone",
        }.isdisjoint(expected))

    def test_clone_stream_presence_checks_only_requested_clone_ids(self):
        requested = {
            app._clone_operating_log_storage_id("greenco-filing-system-clone"),
            app._clone_operating_log_storage_id("greenco-concierge-evolution-test"),
        }
        calls = []

        def read_events(system_id, *, limit):
            calls.append(system_id)
            return []

        with patch.object(app.operational_log, "read_events", side_effect=read_events), \
             patch.object(app.operational_log, "list_systems",
                          side_effect=AssertionError("global inventory is forbidden")):
            result = app._clone_operating_log_presence(requested)

        self.assertEqual(set(result), requested)
        self.assertEqual(set(calls), requested)

    def test_clone_stream_presence_rejects_master_or_unlisted_ids(self):
        with patch.object(app.operational_log, "read_events") as read_events:
            with self.assertRaisesRegex(ValueError, "Clone allowlist"):
                app._clone_operating_log_presence({"greenco-master-control"})
        read_events.assert_not_called()

    def test_app_no_longer_uses_global_operating_log_enumeration(self):
        source = inspect.getsource(app)
        self.assertNotIn("operational_log.list_systems(", source)


if __name__ == "__main__":
    unittest.main()
