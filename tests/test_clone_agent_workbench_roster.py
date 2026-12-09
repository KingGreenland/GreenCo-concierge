import unittest
import re
from pathlib import Path

import app
import internal_test_access


class CloneWorkbenchRosterTests(unittest.TestCase):
    def test_all_service_level_agents_and_research_worker_have_module_bindings(self):
        self.assertEqual(len(app.CLONE_AGENT_TEST_COMPONENTS), 13)
        self.assertEqual(app.CLONE_AGENT_TEST_COMPONENTS["greenco-knowledge-research-worker"], "knowledge_research_worker")
        self.assertTrue(set(app.CLONE_AGENT_TEST_COMPONENTS).issubset(app.CLONE_AGENT_MODULES))
        self.assertEqual(
            app.CLONE_AGENT_MODULES["greenco-knowledge-research-worker"],
            "greenco_knowledge_research_worker",
        )


    def test_every_clone_agent_module_binding_resolves_to_source(self):
        for agent_id, module_name in app.CLONE_AGENT_MODULES.items():
            with self.subTest(agent_id=agent_id, module=module_name):
                if module_name == "__main__":
                    self.assertEqual(agent_id, "greenco-concierge-evolution-test")
                    continue
                self.assertTrue(Path(module_name + ".py").is_file(), module_name)

    def test_every_clone_service_ai_has_workbench_capabilities(self):
        for agent_id in app.CLONE_AGENT_TEST_COMPONENTS:
            with self.subTest(agent_id=agent_id):
                facade = internal_test_access.create_agent_access(agent_id)
                capabilities = facade.program_workbench_capabilities()
                self.assertIn("allowlisted_source_read", capabilities["available"])
                self.assertIn("static_multi_file_review", capabilities["available"])
                self.assertIn("hash_pinned_change_proposals", capabilities["available"])
                self.assertIn("repository_write", capabilities["not_available"])
                knowledge = facade.read_program_source(
                    "knowledge/developer/python-engineering.md"
                )
                self.assertEqual(knowledge["path"], "knowledge/developer/python-engineering.md")
                self.assertEqual(len(knowledge["sha256"]), 64)
                self.assertIn("Python", knowledge["content"])
                english = facade.read_program_source(
                    "knowledge/developer/english-language-foundation.md"
                )
                self.assertEqual(len(english["sha256"]), 64)
                self.assertTrue(english["content"].strip())
                index = Path("knowledge/KNOWLEDGE_LIBRARY_VOLUME_INDEX.md").read_text(encoding="utf-8")
                volumes = re.findall(r"^\|\s*K-[^|]*\|\s*`([^`]+)`\s*\|", index, flags=re.MULTILINE)
                self.assertEqual(len(volumes), 22)
                for volume in volumes:
                    with self.subTest(agent_id=agent_id, volume=volume):
                        source = facade.read_program_source("knowledge/developer/" + volume)
                        self.assertEqual(len(source["sha256"]), 64)
                        self.assertTrue(source["content"].strip())

    def test_research_worker_can_receive_its_own_non_privileged_workbench(self):
        facade = internal_test_access.create_agent_access("greenco-knowledge-research-worker")
        caps = facade.program_workbench_capabilities()
        self.assertEqual(caps["scope"], "clone_repository_only")
        self.assertIn("allowlisted_source_read", caps["available"])
        self.assertIn("repository_write", caps["not_available"])

    def test_master_agents_are_not_in_clone_workbench_roster(self):
        self.assertNotIn("greenco-master-concierge", app.CLONE_AGENT_MODULES)
        self.assertNotIn("greenco-master-control", app.CLONE_AGENT_MODULES)
        self.assertNotIn("greenco-coordination-ai", app.CLONE_AGENT_MODULES)


if __name__ == "__main__":
    unittest.main()
