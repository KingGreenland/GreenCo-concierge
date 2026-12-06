import unittest
from pathlib import Path

import greenco_ai_registry


class AIPresenceAndLifecycleTests(unittest.TestCase):
    def test_evolved_is_a_supported_explicit_lifecycle_state(self):
        self.assertIn("evolved", greenco_ai_registry.EVOLUTION_STATES)

    def test_presence_heartbeat_interval_is_bounded(self):
        for value in (0, 29, 3601):
            with self.subTest(value=value):
                with self.assertRaises(greenco_ai_registry.AIRegistryError):
                    greenco_ai_registry.start_presence_heartbeat(
                        "greenco-test-ai", service_id="test",
                        current_location="test module", interval_seconds=value,
                    )

    def test_discovery_stale_threshold_is_bounded(self):
        for value in (0, 29, 86401):
            with self.subTest(value=value):
                with self.assertRaises(greenco_ai_registry.AIRegistryError):
                    greenco_ai_registry.discover_ais(stale_after_seconds=value)

    def test_discovery_limit_is_bounded(self):
        for value in (0, 501):
            with self.subTest(value=value):
                with self.assertRaises(greenco_ai_registry.AIRegistryError):
                    greenco_ai_registry.discover_ais(limit=value)

    def test_claim_policy_limits_new_ai_and_exempts_evolved_and_evolver(self):
        source = (Path(__file__).resolve().parents[1] / "coordinator_work_orders.py").read_text()
        self.assertIn("q.payload->>'ai_id'", source)
        self.assertIn("ai.current_status->>'evolution_state' = 'evolved'", source)
        self.assertIn("ai.ai_id = 'greenco-program-evolution-ai'", source)
        self.assertIn("active.status = 'processing'", source)
        self.assertIn("def active_work_order_for_ai", source)
        self.assertIn("active.payload->>'ai_id' = q.payload->>'ai_id'", source)
        self.assertIn("pg_advisory_xact_lock", source)

    def test_master_and_evolver_have_periodic_presence_hooks(self):
        app = (Path(__file__).resolve().parents[1] / "app.py").read_text()
        evolver = (Path(__file__).resolve().parents[1] / "program_evolution_ai.py").read_text()
        self.assertIn("start_presence_heartbeat(", app)
        self.assertIn('("greenco_conversation_ai", "greenco-conversation-ai")', app)
        self.assertIn('("greenco_reasoning_core", "greenco-reasoning-core")', app)
        self.assertIn('("concierge_coordination_ai", "greenco-coordination-ai")', app)
        self.assertIn('("fix_coding_ai", "greenco-fix-coding-ai")', app)
        self.assertIn("start_presence_heartbeat(", evolver)
        self.assertIn("interval_seconds=120", app)
        self.assertIn("interval_seconds=120", evolver)


if __name__ == "__main__":
    unittest.main()
