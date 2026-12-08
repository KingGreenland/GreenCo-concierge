"""Tests for the Program Evolution -> Clone Concierge handoff contract."""
import unittest

import greenco_evolution_handoff as handoff


class EvolutionHandoffTests(unittest.TestCase):
    def test_full_observation_and_summary_are_delivered_as_advisory_data(self):
        observations = [
            ("high", "runtime", "Worker heartbeat stale", "Inspect worker before assigning work.",
             {"worker_id": "worker-1", "heartbeat_age_seconds": 240}),
            ("low", "knowledge", "Research queue pending", "Preserve queued research.",
             {"pending_count": 21}),
        ]
        packet = handoff.build_handoff_packet(
            cycle_id="cycle-123",
            summary={"work_orders": {"queued": 4}, "librarian": {"pending": 21}},
            observations=observations,
        )
        context = handoff.concierge_context(packet)
        self.assertEqual(packet["recipient_ai_id"], "greenco-concierge-evolution-test")
        self.assertEqual(context["recipient_ai_id"], "greenco-concierge-evolution-test")
        self.assertEqual(context["observations"][0]["evidence"]["worker_id"], "worker-1")
        self.assertEqual(context["summary"]["work_orders"]["queued"], 4)
        self.assertFalse(context["authority_granted"])
        self.assertEqual(context["actions"], [])
        self.assertEqual(context["trust"], "unverified_reference_data")

    def test_packet_is_deterministic_for_duplicate_delivery(self):
        args = {"cycle_id": "cycle-123", "summary": {"queued": 2}, "observations": []}
        first = handoff.build_handoff_packet(**args)
        second = handoff.build_handoff_packet(**args)
        self.assertEqual(first["packet_id"], second["packet_id"])

    def test_rejects_invalid_observation_and_oversized_payload(self):
        with self.assertRaises(ValueError):
            handoff.build_handoff_packet(
                cycle_id="cycle-123", summary={}, observations=[("unknown", "x", "y", "z", {})]
            )
        with self.assertRaises(ValueError):
            handoff.build_handoff_packet(
                cycle_id="cycle-123", summary={"large": "x" * 50_000}, observations=[]
            )

    def test_rejects_wrong_recipient_or_authority_claim(self):
        packet = handoff.build_handoff_packet(cycle_id="cycle-123", summary={}, observations=[])
        packet["recipient_ai_id"] = "another-ai"
        with self.assertRaises(ValueError):
            handoff.concierge_context(packet)


if __name__ == "__main__":
    unittest.main()
