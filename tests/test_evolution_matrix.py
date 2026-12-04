import unittest

import evolution_matrix


class EvolutionMatrixTests(unittest.TestCase):
    def test_registry_contains_only_known_systems(self):
        self.assertEqual(
            set(evolution_matrix.SYSTEM_ADAPTERS),
            {"concierge_core", "identity_access", "federation_matrix", "media_creator"},
        )

    def test_unknown_system_fails_closed(self):
        with self.assertRaises(ValueError):
            evolution_matrix.run_system(
                "production", baseline_version="base", candidate_version="candidate"
            )

    def test_real_subsystem_adapter_runs_allowlisted_tests_and_blocks_unproven_rollback(self):
        run = evolution_matrix.run_system(
            "media_creator", baseline_version="base-commit",
            candidate_version="candidate-commit",
        )
        by_name = {check.name: check for check in run.checks}
        self.assertEqual(set(by_name), {"observe", "compare", "test", "security", "rollback"})
        self.assertEqual(by_name["observe"].status, "passed")
        self.assertEqual(by_name["compare"].status, "passed")
        self.assertEqual(by_name["test"].status, "passed", by_name["test"].summary)
        self.assertEqual(by_name["security"].status, "passed", by_name["security"].summary)
        self.assertEqual(by_name["rollback"].status, "blocked")
        self.assertFalse(run.readiness()["ready_for_restricted_evolution"])

    def test_rollback_gate_requires_evidence_and_isolated_branch(self):
        run = evolution_matrix.run_system(
            "media_creator", baseline_version="base-commit",
            candidate_version="candidate-commit",
            rollback_evidence="test-evidence/rollback-drill.txt",
            isolated_branch=True,
        )
        rollback = next(check for check in run.checks if check.name == "rollback")
        self.assertEqual(rollback.status, "passed")
        self.assertIn("no rollback was executed", rollback.summary)


if __name__ == "__main__":
    unittest.main()
