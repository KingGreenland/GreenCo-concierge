import unittest

from infrastructure_manager import (
    CapacitySnapshot,
    ScalingPolicy,
    decision_as_dict,
    evaluate_capacity,
)


class InfrastructurePolicyTests(unittest.TestCase):
    def setUp(self):
        self.policy = ScalingPolicy(
            min_instances=1,
            max_instances=5,
            cpu_target_percent=70,
            memory_target_percent=80,
            monthly_budget_usd=300,
            hourly_instance_cost_usd=0.05,
            approved_providers=frozenset({"render"}),
            cooldown_seconds=300,
        )

    def test_scales_out_when_pressure_is_high_and_budget_allows(self):
        result = evaluate_capacity(
            self.policy, CapacitySnapshot("render", 1, 90, 40, 600)
        )
        self.assertEqual(result.action, "scale_out")
        self.assertGreater(result.recommended_instances, 1)
        self.assertFalse(result.execution_authorized)

    def test_blocks_scale_out_over_budget(self):
        expensive = ScalingPolicy(
            1, 5, 70, 80, 10, 0.10, frozenset({"render"}), 300
        )
        result = evaluate_capacity(
            expensive, CapacitySnapshot("render", 1, 100, 100, 600)
        )
        self.assertEqual(result.action, "hold")
        self.assertIn("budget", result.reason.lower())

    def test_scales_in_only_to_minimum(self):
        result = evaluate_capacity(
            self.policy, CapacitySnapshot("render", 2, 10, 10, 600)
        )
        self.assertEqual(result.action, "scale_in")
        self.assertEqual(result.recommended_instances, 1)

    def test_holds_for_unapproved_provider(self):
        result = evaluate_capacity(
            self.policy, CapacitySnapshot("other-cloud", 2, 99, 99, 600)
        )
        self.assertEqual(result.action, "hold")
        self.assertEqual(result.recommended_instances, 2)

    def test_holds_during_cooldown(self):
        result = evaluate_capacity(
            self.policy, CapacitySnapshot("render", 1, 99, 99, 30)
        )
        self.assertEqual(result.action, "hold")
        self.assertEqual(result.recommended_instances, 1)

    def test_json_output_never_authorizes_execution(self):
        result = evaluate_capacity(
            self.policy, CapacitySnapshot("render", 1, 20, 20, 600)
        )
        self.assertIs(decision_as_dict(result)["execution_authorized"], False)

    def test_rejects_invalid_instance_bounds(self):
        bad = ScalingPolicy(3, 1, 70, 80, 300, 0.05, frozenset({"render"}))
        with self.assertRaises(ValueError):
            evaluate_capacity(bad, CapacitySnapshot("render", 1, 20, 20, 600))


if __name__ == "__main__":
    unittest.main()
