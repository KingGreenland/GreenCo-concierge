import tempfile
import unittest
from pathlib import Path

import internal_test_system as testing


class InternalTestSystemTests(unittest.TestCase):
    def test_registry_is_unique_and_uses_known_modes(self):
        self.assertEqual(testing.validate_registry(), [])
        self.assertGreaterEqual(len(testing.COMPONENTS), 15)

    def test_declared_source_files_exist(self):
        report = testing.assess_local_inventory(Path(__file__).resolve().parents[1])
        self.assertEqual(report["status"], "inventory_valid", report["missing_components"])
        self.assertFalse(report["network_accessed"])
        self.assertFalse(report["database_accessed"])
        self.assertFalse(report["modules_imported"])
        self.assertFalse(report["source_executed"])

    def test_unknown_component_is_blocked(self):
        result = testing.plan_test_modes("not-a-real-component", owner_approved=True,
                                         protected_environment_confirmed=True)
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["allowed_modes"], [])

    def test_protected_read_only_requires_both_gates(self):
        component = "matrix_database"
        self.assertNotIn("protected_read_only", testing.plan_test_modes(component)["allowed_modes"])
        self.assertNotIn("protected_read_only", testing.plan_test_modes(
            component, owner_approved=True)["allowed_modes"])
        approved = testing.plan_test_modes(component, owner_approved=True,
                                            protected_environment_confirmed=True)
        self.assertIn("protected_read_only", approved["allowed_modes"])
        self.assertFalse(approved["execution_authorized"])

    def test_sandbox_execution_requires_approval_and_isolation(self):
        denied = testing.plan_test_modes("sandbox_gate", owner_approved=True)
        permitted_for_review = testing.plan_test_modes(
            "sandbox_gate", owner_approved=True, sandbox_isolation_verified=True)
        self.assertNotIn("sandbox_execution", denied["allowed_modes"])
        self.assertIn("sandbox_execution", permitted_for_review["allowed_modes"])
        self.assertFalse(permitted_for_review["execution_authorized"])

    def test_sandbox_execution_is_not_offered_to_non_execution_components(self):
        result = testing.plan_test_modes(
            "matrix_database", owner_approved=True, sandbox_isolation_verified=True)
        self.assertNotIn("sandbox_execution", result["allowed_modes"])

    def test_missing_sources_block_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = testing.assess_local_inventory(tmp)
        self.assertEqual(report["status"], "blocked")
        self.assertEqual(len(report["missing_components"]), len(testing.COMPONENTS))
        self.assertFalse(report["matrix_changed"])

    def test_offline_suite_runs_static_and_synthetic_checks_without_side_effects(self):
        report = testing.run_offline_suite(Path(__file__).resolve().parents[1])
        self.assertEqual(report["status"], "passed", report["tests"])
        self.assertGreater(report["summary"]["source_modules_parsed"], 50)
        self.assertEqual(report["summary"]["failed"], 0)
        self.assertTrue(all(value is False for value in report["safety"].values()))
        self.assertIn("network_probe", report["next_profiles_blocked_until_separate_gates"])

    def test_all_known_specialist_source_modules_have_explicit_domains(self):
        root = Path(__file__).resolve().parents[1]
        rows = testing.discover_source_inventory(root)
        by_path = {row["path"]: row for row in rows}
        missing_files = sorted(
            path for path in testing.SOURCE_DOMAIN_OVERRIDES
            if not (root / path).is_file()
        )
        self.assertEqual(missing_files, [])
        for path, domain in testing.SOURCE_DOMAIN_OVERRIDES.items():
            self.assertEqual(by_path[path]["domain"], domain)
            self.assertTrue(by_path[path]["mapped_to_test_domain"])
        unclassified = [row["path"] for row in rows if not row["mapped_to_test_domain"]]
        self.assertEqual(unclassified, [])

    def test_report_keeps_safety_invariants_false(self):
        report = testing.build_system_assessment(Path(__file__).resolve().parents[1])
        self.assertTrue(all(value is False for value in report["safety_invariants"].values()))
        self.assertIn("network", report["coverage_domains"])
        self.assertIn("evolution", report["coverage_domains"])
        self.assertIn("execution_security", report["coverage_domains"])


if __name__ == "__main__":
    unittest.main()
