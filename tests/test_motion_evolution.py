import tempfile
import unittest
from pathlib import Path

from motion_evolution import (
    AGENT_ROLES, DEFAULT_THRESHOLDS, QUALITY_METRICS,
    MotionCandidate, MotionEvolutionError, Scenario, run_24h_experiment,
)


def good_evaluator(candidate, scenario, tick, segment):
    return {name: 0.95 for name in QUALITY_METRICS}


class MotionEvolutionTests(unittest.TestCase):
    def setUp(self):
        self.candidate = MotionCandidate("candidate-a", "0.1", "test candidate")
        self.baseline = MotionCandidate("baseline", "0.1", "known baseline")
        self.scenarios = [Scenario("moose-stream", "walk, slip, recover, climb")]

    def test_runs_accelerated_24h_schedule(self):
        report = run_24h_experiment(
            self.candidate, self.scenarios, good_evaluator, baseline=self.baseline
        )
        self.assertEqual(report.ticks_completed, 1440)
        self.assertEqual(report.segments_completed, 5)
        self.assertEqual(report.decision, "eligible_for_human_review")
        self.assertEqual(len(report.role_log), len(AGENT_ROLES))

    def test_rejects_missing_metrics(self):
        with self.assertRaises(MotionEvolutionError):
            run_24h_experiment(
                self.candidate, self.scenarios,
                lambda *args: {"gait_plausibility": 0.9}
            )

    def test_rejects_out_of_range_metric(self):
        def invalid(*args):
            return {name: 1.2 for name in QUALITY_METRICS}
        with self.assertRaises(MotionEvolutionError):
            run_24h_experiment(self.candidate, self.scenarios, invalid)

    def test_rejects_candidate_below_gate(self):
        def weak(*args):
            return {name: 0.5 for name in QUALITY_METRICS}
        report = run_24h_experiment(self.candidate, self.scenarios, weak)
        self.assertEqual(report.decision, "reject_or_revise")

    def test_no_regression_gate_compares_baseline(self):
        def regressed(candidate, scenario, tick, segment):
            value = 0.60 if candidate.candidate_id == "candidate-a" else 0.95
            return {name: value for name in QUALITY_METRICS}
        report = run_24h_experiment(
            self.candidate, self.scenarios, regressed, baseline=self.baseline
        )
        self.assertFalse(report.gates["no_regression_reference_match"])

    def test_report_is_immutable_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "run.json"
            run_24h_experiment(
                self.candidate, self.scenarios, good_evaluator, output_path=path
            )
            with self.assertRaises(FileExistsError):
                run_24h_experiment(
                    self.candidate, self.scenarios, good_evaluator, output_path=path
                )


if __name__ == "__main__":
    unittest.main()
