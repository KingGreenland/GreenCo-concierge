import tempfile
import unittest
from pathlib import Path

import internal_test_system as testing


class InternalTestSystemTests(unittest.TestCase):
    def test_registry_is_unique_and_uses_known_modes(self):
        self.assertEqual(testing.validate_registry(), [])
        self.assertGreaterEqual(len(testing.COMPONENTS), 15)
        evolution = next(row for row in testing.COMPONENTS if row["id"] == "program_evolution_review")
        self.assertEqual(evolution["module"], "component_evolution_review.py")
        self.assertIn("integration_simulation", evolution["safe_tests"])

    def test_declared_source_files_exist(self):
        report = testing.assess_local_inventory(Path(__file__).resolve().parents[1])
        self.assertEqual(report["status"], "inventory_valid", report["missing_components"])
        self.assertFalse(report["network_accessed"])
        self.assertFalse(report["database_accessed"])
        self.assertFalse(report["modules_imported"])
        self.assertFalse(report["source_executed"])

    def test_import_time_side_effect_audit_skips_function_bodies_and_main_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "fixture.py"
            source.write_text(
                "import database\n"
                "database.connection()\n"
                "def safe_function():\n    database.connection()\n"
                "if __name__ == '__main__':\n    database.initialize()\n"
                "class UnsafeImport:\n    database.initialize_once()\n",
                encoding="utf-8",
            )
            findings = testing.audit_import_time_side_effects(tmp)
        self.assertEqual(len(findings), 2)
        self.assertEqual({item["call"] for item in findings}, {
            "database.connection", "database.initialize_once",
        })
        self.assertEqual([item["line"] for item in findings], [2, 8])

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

    def test_network_probe_requires_owner_and_verified_clone(self):
        component = "network_monitor"
        self.assertNotIn("network_probe", testing.plan_test_modes(component)["allowed_modes"])
        approved = testing.plan_test_modes(
            component, owner_approved=True, protected_environment_confirmed=True,
        )
        self.assertIn("network_probe", approved["allowed_modes"])
        self.assertFalse(approved["execution_authorized"])

    def test_capacity_smoke_profile_is_owner_and_clone_gated(self):
        component = "network_monitor"
        self.assertNotIn("capacity_smoke", testing.plan_test_modes(component)["allowed_modes"])
        approved = testing.plan_test_modes(
            component, owner_approved=True, protected_environment_confirmed=True,
        )
        self.assertIn("capacity_smoke", approved["allowed_modes"])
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
        self.assertGreater(report["summary"]["simulation_tests_run"], 0)
        self.assertEqual(report["summary"]["simulation_tests_failed"], 0)
        self.assertEqual(report["summary"]["import_time_side_effect_findings"], 0,
                         report["import_time_side_effect_findings"])
        self.assertTrue(all(value is False for value in report["safety"].values()))
        self.assertIn("network_probe", report["next_profiles_blocked_until_separate_gates"])

    def test_report_keeps_safety_invariants_false(self):
        report = testing.build_system_assessment(Path(__file__).resolve().parents[1])
        self.assertTrue(all(value is False for value in report["safety_invariants"].values()))
        self.assertIn("network", report["coverage_domains"])
        self.assertIn("evolution", report["coverage_domains"])
        self.assertIn("execution_security", report["coverage_domains"])


if __name__ == "__main__":
    unittest.main()
