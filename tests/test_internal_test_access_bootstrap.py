import ast
import unittest

import greenco_ai_registry
from pathlib import Path


class SharedTestAccessBootstrapTests(unittest.TestCase):
    def test_clone_concierge_imports_and_binds_shared_service_to_evolver(self):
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
        self.assertIn("program_evolution_ai.internal_test_access = internal_test_access_service.create_agent_access(", source)

    def test_runtime_specialist_loader_injects_shared_interface_before_self_report(self):
        source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
        binding = "module.internal_test_access = internal_test_access_service.create_agent_access(ai_id)"
        self.assertIn(binding, source)
        self.assertLess(source.index(binding), source.index("module.self_report()"))

    def test_loaded_network_data_and_specialist_modules_receive_shared_service(self):
        source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
        self.assertIn("def _bind_shared_internal_test_access():", source)
        self.assertIn('repository_root = os.path.realpath(os.path.dirname(__file__))', source)
        self.assertIn("internal_test_access_service.bind_loaded_modules(sys.modules, repository_root)", source)
        self.assertIn("_bind_shared_internal_test_access()", source)

    def test_evolver_and_concierge_receive_dedicated_facades(self):
        source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
        self.assertIn('internal_test_access = internal_test_access_service.create_agent_access("greenco-concierge-evolution-test")', source)
        self.assertIn('program_evolution_ai.internal_test_access = internal_test_access_service.create_agent_access(', source)
        self.assertIn('module.internal_test_access = internal_test_access_service.create_agent_access(ai_id)', source)

    def test_clone_concierge_receives_central_operating_log_index(self):
        source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
        self.assertIn("internal_test_access.list_operating_log_streams = operational_log.list_systems", source)
        self.assertIn("internal_test_access.read_operating_log_stream = operational_log.read_events", source)
        self.assertIn("internal_test_access.verify_operating_log_stream = operational_log.verify_chain", source)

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
