import json
import unittest
from datetime import datetime, timezone

import greenco_evolution_handoff


class EvolutionHandoffJsonSafetyTests(unittest.TestCase):
    def test_handoff_packet_normalizes_database_timestamps_for_json_work_orders(self):
        sampled_at = datetime(2026, 12, 6, 2, 49, tzinfo=timezone.utc)
        packet = greenco_evolution_handoff.build_handoff_packet(
            cycle_id="cycle-json-safe",
            summary={"system_performance": {"sampled_at": sampled_at}},
            observations=[
                ("medium", "monitoring", "Timestamp observed", "Database timestamp in evidence.",
                 {"first_seen_at": sampled_at})
            ],
        )

        encoded = json.dumps(packet, sort_keys=True, separators=(",", ":"))
        self.assertIn("2026-12-06", encoded)
        self.assertIsInstance(packet["summary"]["system_performance"]["sampled_at"], str)
        self.assertIsInstance(packet["observations"][0]["evidence"]["first_seen_at"], str)
        self.assertFalse(packet["authority_granted"])
        self.assertFalse(packet["permission_changes_allowed"])
        self.assertFalse(packet["execution_performed"])

    def test_concierge_context_keeps_normalized_advisory_data_non_authorizing(self):
        packet = greenco_evolution_handoff.build_handoff_packet(
            cycle_id="cycle-context",
            summary={"queue": {"observed_at": datetime(2026, 12, 6, tzinfo=timezone.utc)}},
            observations=[],
        )

        context = greenco_evolution_handoff.concierge_context(packet)
        json.dumps(context)
        self.assertFalse(context["authority_granted"])
        self.assertEqual(context["actions"], [])
        self.assertIsInstance(context["summary"]["queue"]["observed_at"], str)


if __name__ == "__main__":
    unittest.main()
