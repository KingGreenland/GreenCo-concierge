import unittest

import greenco_ai_evolution_gate


class AIEvolutionCompletionGateTests(unittest.TestCase):
    def test_missing_curriculum_logic_and_runtime_evidence_never_marks_agent_evolved(self):
        evidence = {
            "source_review_passed": True,
            "curriculum_completed": False,
            "domain_logic_validated": False,
            "unit_tests_passed": False,
            "integration_tests_passed": False,
            "regression_tests_passed": False,
            "security_review_passed": False,
            "open_critical_findings_zero": False,
        }

        result = greenco_ai_evolution_gate.evaluate_evolution_completion(evidence)

        self.assertFalse(result["evolved"])
        self.assertEqual(result["status"], "incomplete")
        self.assertIn("curriculum_completed", result["missing_evidence"])
        self.assertIn("domain_logic_validated", result["missing_evidence"])
        self.assertFalse(result["model_weight_training_claimed"])
        self.assertFalse(result["deployment_authorized"])

    def test_all_required_evidence_and_nonzero_test_counts_are_required(self):
        evidence = {key: True for key in greenco_ai_evolution_gate.REQUIRED_EVIDENCE}
        evidence["test_counts"] = {"unit": 12, "integration": 4, "regression": 7}

        result = greenco_ai_evolution_gate.evaluate_evolution_completion(evidence)

        self.assertTrue(result["evolved"])
        self.assertEqual(result["status"], "evolved")
        self.assertEqual(result["completion_percent"], 100.0)
        self.assertEqual(result["missing_evidence"], [])

    def test_zero_or_invalid_test_counts_block_completion(self):
        evidence = {key: True for key in greenco_ai_evolution_gate.REQUIRED_EVIDENCE}
        evidence["test_counts"] = {"unit": 10, "integration": 0, "regression": True}

        result = greenco_ai_evolution_gate.evaluate_evolution_completion(evidence)

        self.assertFalse(result["evolved"])
        self.assertIn("test_counts.integration", result["missing_evidence"])
        self.assertIn("test_counts.regression", result["missing_evidence"])

    def test_non_object_evidence_is_rejected(self):
        with self.assertRaises(TypeError):
            greenco_ai_evolution_gate.evaluate_evolution_completion([])


if __name__ == "__main__":
    unittest.main()
