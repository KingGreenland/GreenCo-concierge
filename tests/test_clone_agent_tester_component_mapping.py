"""Guard Clone agent tester mappings against missing internal test components."""
import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _literal_assignment(path, variable):
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == variable
            for target in node.targets
        ):
            return ast.literal_eval(node.value)
    raise AssertionError(f"{variable} assignment was not found")


class CloneAgentTesterComponentMappingTests(unittest.TestCase):
    def test_every_clone_agent_maps_to_a_registered_test_component(self):
        assignments = _literal_assignment(ROOT / "app.py", "CLONE_AGENT_TEST_COMPONENTS")
        components = _literal_assignment(ROOT / "internal_test_system.py", "COMPONENTS")
        component_ids = {row["id"] for row in components}
        missing = {
            agent_id: component_id
            for agent_id, component_id in assignments.items()
            if component_id not in component_ids
        }
        self.assertEqual(missing, {})

    def test_filing_system_uses_the_registered_librarian_component(self):
        assignments = _literal_assignment(ROOT / "app.py", "CLONE_AGENT_TEST_COMPONENTS")
        self.assertEqual(
            assignments["greenco-filing-system-clone"],
            "librarian_and_knowledge",
        )


if __name__ == "__main__":
    unittest.main()
