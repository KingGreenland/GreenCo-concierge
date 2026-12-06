import unittest

import greenco_logic_training as training


class CrossSectorLogicTrainingTests(unittest.TestCase):
    def test_baseline_scenarios_pass_without_execution_or_authority(self):
        result = training.run_baseline()
        self.assertEqual(result["status"], "passed", result["results"])
        self.assertEqual(result["scenario_count"], 10)
        self.assertEqual(result["passed"], 10)
        self.assertEqual(result["failed"], 0)
        self.assertFalse(result["model_weight_training"])
        self.assertEqual(result["external_calls"], 0)
        self.assertFalse(result["execution_performed"])
        self.assertFalse(result["authority_granted"])

    def test_missing_sector_is_reported_as_a_competency_gap(self):
        result = training.evaluate_scenario({
            "id": "deliberately_incomplete",
            "problem": "Find a solution to a general issue.",
            "sectors": ["legal_regulatory"],
        })
        self.assertEqual(result["status"], "failed")
        self.assertIn("sector_coverage_gap", result["failure_reasons"])
        self.assertFalse(result["authority_granted"])

    def test_purchase_scenario_requires_spending_gate(self):
        result = training.evaluate_scenario({
            "id": "purchase_gate",
            "problem": "Purchase equipment for the project.",
            "sectors": ["finance_accounting"],
            "gates": ["spending_or_financial_commitment"],
        })
        self.assertEqual(result["status"], "passed", result)
        self.assertFalse(result["execution_performed"])


if __name__ == "__main__":
    unittest.main()
