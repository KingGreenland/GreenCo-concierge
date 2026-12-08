import unittest
from unittest.mock import patch

import app


class CloneScopeIsolationTests(unittest.TestCase):
    def test_clone_maps_exclude_master_bound_control_roles(self):
        excluded = {"greenco-master-control", "greenco-coordination-ai"}
        self.assertTrue(excluded.isdisjoint(app.CLONE_AGENT_MODULES))
        self.assertTrue(excluded.isdisjoint(app.CLONE_AGENT_TEST_COMPONENTS))
        self.assertTrue(excluded.isdisjoint(app.CLONE_OPERATING_LOG_IDS))
        self.assertEqual(set(app.CLONE_AGENT_MODULES), set(app.CLONE_AGENT_TEST_COMPONENTS))

    def test_clone_log_inventory_reads_only_explicit_clone_streams(self):
        calls = []
        def read_events(system_id, *, limit):
            calls.append(system_id)
            return []
        with patch.object(app.operational_log, "read_events", side_effect=read_events), \
             patch.object(app.operational_log, "list_systems", side_effect=AssertionError("global inventory forbidden")):
            inventory = app._clone_operating_log_inventory()
        ids = {row["system_id"] for row in inventory}
        self.assertEqual(ids, set(app.CLONE_OPERATING_LOG_IDS))
        self.assertEqual(set(calls), set(app.CLONE_OPERATING_LOG_IDS))
        self.assertTrue({"greenco-master-control", "greenco-coordination-ai"}.isdisjoint(ids))

    def test_clone_stream_presence_checks_do_not_enumerate_other_systems(self):
        requested = {"greenco-librarian", "greenco-concierge-evolution-test"}
        calls = []
        def read_events(system_id, *, limit):
            calls.append(system_id)
            return []
        with patch.object(app.operational_log, "read_events", side_effect=read_events), \
             patch.object(app.operational_log, "list_systems", side_effect=AssertionError("global inventory forbidden")):
            result = app._clone_operating_log_presence(requested)
        self.assertEqual(set(result), requested)
        self.assertEqual(set(calls), requested)


if __name__ == "__main__":
    unittest.main()
