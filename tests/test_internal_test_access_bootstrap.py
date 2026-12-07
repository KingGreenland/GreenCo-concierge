import ast
import unittest

import greenco_ai_registry
from pathlib import Path


class SharedTestAccessBootstrapTests(unittest.TestCase):
    def test_master_concierge_imports_and_binds_shared_service_to_evolver(self):
        source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
        tree = ast.parse(source, filename="app.py")
        imports = {
            alias.name
            for node in ast.walk(tree)
            if isinstance(node, ast.Import)
            for alias in node.names
        }
        self.assertIn("internal_test_access", imports)
        self.assertIn("program_evolution_ai", imports)
        self.assertIn(
            "program_evolution_ai.internal_test_access = internal_test_access",
            source,
        )

    def test_runtime_specialist_loader_injects_shared_interface_before_self_report(self):
        source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
        self.assertIn("module.internal_test_access = internal_test_access", source)
        self.assertLess(
            source.index("module.internal_test_access = internal_test_access"),
            source.index("module.self_report()"),
        )

    def test_runtime_agent_registration_appends_a_startup_operating_event(self):
        source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
        self.assertIn("internal_test_access.record_agent_operation(", source)
        self.assertIn('"startup_registration"', source)
        self.assertIn('"greenco-master-concierge"', source)
        self.assertIn('"greenco-program-evolution-ai"', source)
        self.assertIn("GreenCo agent operating log unavailable", source)

    def test_every_loaded_system_module_gets_an_operating_log_identity(self):
        source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
        self.assertIn("_SHARED_TEST_BOUND_MODULES = []", source)
        self.assertIn("bound_modules.append(getattr(module, \"__name__\", \"unknown_module\"))", source)
        self.assertIn("record_system_startup_events(", source)
        self.assertIn("GreenCo system operating logs initialized", source)

    def test_loaded_network_data_and_specialist_modules_receive_shared_service(self):
        source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
        self.assertIn("def _bind_shared_internal_test_access():", source)
        self.assertIn('repository_root = os.path.realpath(os.path.dirname(__file__))', source)
        self.assertIn('setattr(module, "internal_test_access", internal_test_access)', source)
        self.assertIn("_bind_shared_internal_test_access()", source)

    def test_greenCo_scheduler_starts_only_after_early_listener_binds(self):
        root = Path(__file__).resolve().parents[1]
        app_source = (root / "app.py").read_text(encoding="utf-8")
        bootstrap_source = (root / "greenco_bootstrap.py").read_text(encoding="utf-8")
        self.assertIn("start_internal_test_scheduler()", app_source)
        self.assertIn('"GREENCO_INTERNAL_TESTING_ENABLED", "true"', app_source)
        run_body = bootstrap_source[bootstrap_source.index("def run():"):]
        self.assertLess(
            run_body.index('ThreadingHTTPServer(("0.0.0.0", port), BootstrapHandler)'),
            run_body.index("target=_load_application"),
        )
        self.assertIn('importlib.import_module("app")', bootstrap_source)

    def test_active_agent_registry_advertises_shared_test_access(self):
        capabilities = greenco_ai_registry._runtime_capabilities(
            ["user_conversation"], "available"
        )
        self.assertIn("internal_test_access", capabilities)

    def test_inactive_catalog_entry_is_not_mislabeled_as_live_access(self):
        capabilities = greenco_ai_registry._runtime_capabilities(
            ["user_conversation"], "unknown"
        )
        self.assertNotIn("internal_test_access", capabilities)


if __name__ == "__main__":
    unittest.main()
