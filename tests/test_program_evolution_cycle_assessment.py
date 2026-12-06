import unittest
from unittest.mock import patch

import greenco_logic_training
import program_evolution_ai


class ProgramEvolutionCycleAssessmentTests(unittest.TestCase):
    @patch.object(greenco_logic_training, "run_baseline")
    def test_each_cycle_uses_deterministic_cross_sector_baseline(self, baseline):
        baseline.return_value = {
            "status": "passed", "scenario_count": 10, "passed": 10, "failed": 0,
        }

        result = program_evolution_ai._run_cycle_logic_assessment()

        baseline.assert_called_once_with()
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["scenario_count"], 10)
        self.assertEqual(result["test_scope"], "Master Concierge cross-sector logic baseline")
        self.assertFalse(result["source_execution"])
        self.assertFalse(result["external_provider_calls"])

    @patch.object(greenco_logic_training, "run_baseline", return_value=[])
    def test_cycle_assessment_rejects_unstructured_test_output(self, baseline):
        with self.assertRaises(TypeError):
            program_evolution_ai._run_cycle_logic_assessment()


if __name__ == "__main__":
    unittest.main()
