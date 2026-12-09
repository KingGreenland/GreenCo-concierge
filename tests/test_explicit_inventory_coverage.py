"""Regression tests for fail-closed, explicit clone source inventory coverage."""
from __future__ import annotations
import tempfile
import unittest
from pathlib import Path
import internal_test_system as testing

class ExplicitInventoryCoverageTests(unittest.TestCase):
    def _fixture(self, root):
        for component in testing.COMPONENTS:
            target = root / component["module"]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("# registered fixture\\n", encoding="utf-8")
        for component in testing.COMPONENTS:
            for dependency in component.get("dependencies", []):
                target = root / dependency
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text("# dependency fixture\\n", encoding="utf-8")

    def test_registered_modules_are_not_unregistered(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._fixture(root)
            report = testing.build_system_assessment(root)
        self.assertEqual(report["unregistered_source_module_count"], 0)
        self.assertEqual(report["dependency_gaps"], [])

    def test_heuristically_classified_module_still_requires_registration(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._fixture(root)
            (root / "network_helper.py").write_text("# helper\\n", encoding="utf-8")
            report = testing.build_system_assessment(root)
        self.assertIn("network_helper.py", [row["path"] for row in report["unregistered_source_modules"]])
        self.assertFalse(report["source_inventory_complete"])
        self.assertEqual(report["overall_status"], "inventory_incomplete")

    def test_missing_dependency_blocks_inventory_completion(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._fixture(root)
            (root / "owner_auth.py").unlink()
            report = testing.build_system_assessment(root)
        self.assertTrue(any(row["dependency"] == "owner_auth.py" for row in report["dependency_gaps"]))
        self.assertFalse(report["source_inventory_complete"])

if __name__ == "__main__":
    unittest.main()