import tempfile
import unittest
from pathlib import Path

import internal_runtime_surface_inventory as inventory


class RuntimeSurfaceInventoryTests(unittest.TestCase):
    def write(self, root, path, content):
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    def test_discovers_literal_regex_routes_tables_and_workers(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write(root, "app.py", """
import re
class Handler:
    def do_GET(self):
        path = self.path
        if path == "/api/alpha":
            pass
        if path in {"/api/beta", "/api/gamma"}:
            pass
        if re.fullmatch(r"/api/items/[0-9]+", path):
            pass
    def do_POST(self):
        if path == "/api/create":
            pass
""")
            self.write(root, "database.py", """
SCHEMA = '''
CREATE TABLE IF NOT EXISTS alpha_records (id INTEGER);
CREATE TABLE beta_records (id INTEGER);
'''
""")
            self.write(root, "sample_worker.py", """
def run_once():
    return None
""")
            self.write(root, "tests/test_app.py", """
def test_alpha():
    assert "/api/alpha" == "/api/alpha"
    assert "alpha_records" == "alpha_records"
    assert "sample_worker" == "sample_worker"
""")
            report = inventory.discover_runtime_surface_inventory(root)
        self.assertEqual(report["inventory_status"], "complete")
        self.assertEqual(report["counts"]["routes"], 5)
        self.assertEqual(report["counts"]["database_tables"], 2)
        self.assertEqual(report["counts"]["worker_surfaces"], 1)
        self.assertEqual(report["coverage_status"], "test_mapping_gaps")
        self.assertEqual(report["counts"]["routes_without_static_test_reference"], 4)
        self.assertFalse(report["safety"]["project_code_executed"])
        self.assertFalse(report["safety"]["sql_executed"])

    def test_runtime_surface_inventory_is_registered_in_internal_test_catalog(self):
        import internal_test_system
        component = next(
            row for row in internal_test_system.COMPONENTS
            if row["id"] == "runtime_surface_inventory"
        )
        self.assertEqual(component["module"], "internal_runtime_surface_inventory.py")
        self.assertIn("static", component["safe_tests"])
        self.assertIn("synthetic", component["safe_tests"])
        self.assertEqual(component["protected_tests"], [])

    def test_current_repository_surface_report_fits_clone_bridge_response_limit(self):
        import json
        root = Path(__file__).resolve().parents[1]
        report = inventory.discover_runtime_surface_inventory(root)
        self.assertEqual(report["inventory_status"], "complete", report["errors"])
        self.assertGreater(report["counts"]["routes"], 0)
        self.assertGreater(report["counts"]["database_tables"], 0)
        self.assertGreater(report["counts"]["worker_surfaces"], 0)
        self.assertLessEqual(len(json.dumps(report).encode("utf-8")), 128000)
        self.assertFalse(report["safety"]["project_code_executed"])

    def test_missing_app_or_schema_definitions_are_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            report = inventory.discover_runtime_surface_inventory(root)
        self.assertEqual(report["inventory_status"], "incomplete")
        self.assertTrue(report["errors"])

    def test_test_references_are_not_misrepresented_as_execution_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write(root, "app.py", 'class Handler:\n def do_GET(self):\n  if path == "/api/alpha": pass\n')
            self.write(root, "database.py", "CREATE TABLE alpha_records (id INTEGER);")
            self.write(root, "tests/test_app.py", '"/api/alpha" "alpha_records"')
            report = inventory.discover_runtime_surface_inventory(root)
        self.assertEqual(report["coverage_status"], "static_references_complete")
        self.assertIn("does not prove test execution", report["evidence_semantics"])


if __name__ == "__main__":
    unittest.main()
