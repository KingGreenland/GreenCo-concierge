import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import greenco_ai_evolution_campaign


class AIEvolutionSourceInspectionTests(unittest.TestCase):
    def test_source_review_hashes_code_and_finds_matching_tests_without_execution(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "agent.py").write_text("def answer():\n    return 42\n", encoding="utf-8")
            tests = root / "tests"
            tests.mkdir()
            (tests / "test_agent.py").write_text("import unittest\n", encoding="utf-8")

            with patch.object(greenco_ai_evolution_campaign, "MODULE_ROOT", root), \
                 patch.object(greenco_ai_evolution_campaign, "TESTS_ROOT", tests):
                result = greenco_ai_evolution_campaign._inspect_ai_source({
                    "ai_id": "test-agent", "module_ref": "agent.py",
                })

        self.assertEqual(result["status"], "reviewed")
        self.assertTrue(result["syntax_ok"])
        self.assertEqual(result["file_count"], 1)
        self.assertTrue(result["files"][0]["sha256"])
        self.assertIn("test_agent.py", result["files"][0]["matching_test_files"])
        self.assertFalse(result["source_execution"])
        self.assertIn("not_run_in_runtime", result["test_execution"])
        coding_review = result["files"][0]["fix_coding_review"]
        self.assertEqual(coding_review["status"], "static_review_passed")
        self.assertFalse(coding_review["repair_required"])
        self.assertTrue(coding_review["owner_approval_required"])
        self.assertTrue(coding_review["program_generation_handoff"]["requires_human_review"])
        self.assertFalse(coding_review["program_generation_handoff"]["execution_authorized"])
        self.assertFalse(coding_review["program_generation_handoff"]["deployment_authorized"])
        self.assertFalse(coding_review["source_modified"])

    def test_source_review_flags_syntax_errors_and_rejects_path_escape(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "broken.py").write_text("def broken(:\n    pass\n", encoding="utf-8")
            with patch.object(greenco_ai_evolution_campaign, "MODULE_ROOT", root), \
                 patch.object(greenco_ai_evolution_campaign, "TESTS_ROOT", root / "tests"):
                syntax_result = greenco_ai_evolution_campaign._inspect_ai_source({
                    "ai_id": "broken-agent", "module_ref": "broken.py",
                })
                escape_result = greenco_ai_evolution_campaign._inspect_ai_source({
                    "ai_id": "escape-agent", "module_ref": "../outside.py",
                })

        self.assertEqual(syntax_result["status"], "incomplete")
        self.assertFalse(syntax_result["syntax_ok"])
        self.assertEqual(syntax_result["files"][0]["status"], "syntax_error")
        self.assertTrue(syntax_result["files"][0]["fix_coding_review"]["repair_required"])
        self.assertFalse(syntax_result["files"][0]["fix_coding_review"]["source_modified"])
        self.assertIn(escape_result["files"][0]["status"], {"missing", "rejected_path"})
        self.assertFalse(escape_result["source_execution"])


if __name__ == "__main__":
    unittest.main()
