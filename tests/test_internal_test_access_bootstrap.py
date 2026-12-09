import ast
import unittest
from pathlib import Path


class SharedTestAccessBootstrapTests(unittest.TestCase):
    def test_clone_concierge_imports_test_service_and_evolver(self):
        source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
        tree = ast.parse(source, filename="app.py")
        imports = {
            alias.name
            for node in ast.walk(tree)
            if isinstance(node, ast.Import)
            for alias in node.names
        }
        self.assertIn("internal_test_access", imports)
        self.assertIn("import sys", source)
        self.assertIn("greenco_agent_tester", imports)
        self.assertIn("program_evolution_ai", imports)
        self.assertIn('"greenco-program-evolution-ai": "program_evolution_ai"', source)

    def test_runtime_binds_facades_before_module_self_reports(self):
        source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
        self.assertIn("module.internal_test_access = CLONE_AGENT_TEST_ACCESS[ai_id]", source)
        self.assertIn("module.agent_tester = CLONE_AGENT_TESTERS[ai_id]", source)
        self.assertLess(source.index("_initialize_clone_agent_testers()"), source.index("module.self_report()"))

    def test_all_thirteen_roles_have_module_and_component_mappings(self):
        source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
        self.assertIn("CLONE_AGENT_MODULES = {", source)
        self.assertIn("CLONE_AGENT_TEST_COMPONENTS = {", source)
        self.assertIn('"greenco-filing-system-clone": "greenco_knowledge_matrix"', source)
        self.assertIn('"greenco-video-evolution-ai": "video_worker_client"', source)

    def test_evolver_and_concierge_receive_dedicated_facades_and_testers(self):
        source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
        self.assertIn('CLONE_CONCIERGE_TEST_ACCESS = CLONE_AGENT_TEST_ACCESS["greenco-concierge-evolution-test"]', source)
        self.assertIn('CLONE_CONCIERGE_TESTER = CLONE_AGENT_TESTERS["greenco-concierge-evolution-test"]', source)
        self.assertIn('globals()["internal_test_access"] = CLONE_CONCIERGE_TEST_ACCESS', source)
        self.assertIn('globals()["agent_tester"] = CLONE_CONCIERGE_TESTER', source)

    def test_each_agent_facade_exposes_only_its_own_operating_log(self):
        source = (Path(__file__).resolve().parents[1] / "internal_test_access.py").read_text(encoding="utf-8")
        self.assertIn("def read_own_operating_log(self, *, limit=100)", source)
        self.assertIn("return self.operational_log.read(limit=limit)", source)
        self.assertIn("def record_operational_event", source)

    def test_active_clone_presence_advertises_shared_test_access(self):
        source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
        self.assertIn('if is_test_deployment and "internal_test_access" not in _presence_capabilities:', source)
        self.assertIn('_presence_capabilities.append("internal_test_access")', source)

    def test_control_roles_remain_gated_from_master_bound_runtime(self):
        source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
        self.assertIn('module_name in {"greenco_master_control", "concierge_coordination_ai"}', source)
        self.assertIn('"greenco-master-control"', source)
        self.assertIn('"greenco-coordination-ai"', source)


if __name__ == "__main__":
    unittest.main()
