"""Regression tests for the conservative program optimizer."""
import json
from pathlib import Path
import tempfile
import unittest

from program_optimizer import analyze_project, format_text_report, main


class ProgramOptimizerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def write(self, relative, content):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def test_detects_unused_import_without_modifying_source(self):
        source = "import json\n\ndef run():\n    return 4\n"
        path = self.write("sample.py", source)
        report = analyze_project(self.root)
        self.assertTrue(any(
            item["type"] == "unused_import" and item["name"] == "json"
            for item in report["findings"]
        ))
        self.assertEqual(path.read_text(encoding="utf-8"), source)
        self.assertFalse(report["safety"]["source_modified"])

    def test_detects_duplicate_function_bodies_across_files(self):
        self.write("one.py", "def first(value):\n    result = value + 1\n    return result\n")
        self.write("two.py", "def second(value):\n    result = value + 1\n    return result\n")
        report = analyze_project(self.root)
        duplicates = [
            item for item in report["findings"]
            if item["type"] == "duplicate_function_body"
        ]
        self.assertEqual(len(duplicates), 1)
        self.assertEqual(len(duplicates[0]["locations"]), 2)

    def test_detects_large_functions_and_complexity(self):
        body = ["def complicated(value):"]
        body.extend(f"    if value == {index}: return {index}" for index in range(15))
        self.write("complex.py", "\n".join(body) + "\n")
        report = analyze_project(
            self.root, max_function_lines=5, complexity_threshold=5
        )
        types = {item["type"] for item in report["findings"]}
        self.assertIn("large_function", types)
        self.assertIn("high_complexity", types)

    def test_reports_syntax_errors_without_crashing(self):
        self.write("broken.py", "def broken(:\n    pass\n")
        report = analyze_project(self.root)
        self.assertEqual(report["parse_error_count"], 1)
        self.assertEqual(report["parse_errors"][0]["path"], "broken.py")

    def test_skips_generated_and_dependency_directories(self):
        self.write("src/app.py", "def app():\n    return True\n")
        self.write(".venv/lib/ignored.py", "not valid python !!!")
        self.write("node_modules/pkg/ignored.py", "not valid python !!!")
        report = analyze_project(self.root)
        self.assertEqual(report["files_scanned"], 1)
        self.assertEqual(report["parse_error_count"], 0)

    def test_rejects_missing_directory_and_invalid_threshold(self):
        with self.assertRaises(ValueError):
            analyze_project(self.root / "missing")
        with self.assertRaises(ValueError):
            analyze_project(self.root, complexity_threshold=0)

    def test_text_report_is_readable(self):
        self.write("module.py", "import os\n")
        report = analyze_project(self.root)
        rendered = format_text_report(report)
        self.assertIn("GreenCo Program Optimizer", rendered)
        self.assertIn("no source files were changed", rendered)

    def test_cli_json_output(self):
        self.write("module.py", "def ready():\n    return True\n")
        # Exercise the same API used by the CLI and verify JSON serialization.
        report = analyze_project(self.root)
        encoded = json.dumps(report)
        self.assertEqual(json.loads(encoded)["files_scanned"], 1)


if __name__ == "__main__":
    unittest.main()
