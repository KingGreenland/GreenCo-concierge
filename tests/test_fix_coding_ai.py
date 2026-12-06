import unittest

import fix_coding_ai


class FixCodingAITests(unittest.TestCase):
    def test_python_syntax_error_creates_repair_and_concierge_handoff(self):
        result = fix_coding_ai.review_source({
            "title": "Broken sample", "language": "python",
            "source": "def run(:\n    pass\n", "file_manifest": ["main.py"]
        })
        self.assertEqual(result["status"], "repair_recommended")
        self.assertTrue(result["repair_required"])
        self.assertEqual(result["findings"][0]["code"], "PYTHON_SYNTAX_ERROR")
        self.assertEqual(result["program_generation_handoff"]["recipient"], "program_creation_ai")
        self.assertTrue(result["program_generation_handoff"]["requires_human_review"])
        self.assertTrue(result["program_generation_handoff"]["machine_validation_required"])
        self.assertEqual(result["concierge_handoff"]["payload"]["items"][0]["class"], "verification_gap")

    def test_valid_python_with_stub_flags_incomplete_implementation(self):
        result = fix_coding_ai.review_source({
            "language": "python", "source": "def run():\n    pass\n",
            "file_manifest": ["main.py"]
        })
        self.assertTrue(any(x["code"] == "EMPTY_IMPLEMENTATION" for x in result["findings"]))
        self.assertFalse(any(x["code"] == "MISSING_FINAL_NEWLINE" for x in result["findings"]))

    def test_exception_classes_with_pass_are_not_reported_as_empty_implementations(self):
        result = fix_coding_ai.review_source({
            "language": "python",
            "source": "class CoordinationError(Exception):\n    pass\n",
            "file_manifest": ["errors.py"]
        })
        self.assertFalse(any(x["code"] == "EMPTY_IMPLEMENTATION" for x in result["findings"]))

    def test_marker_detector_ignores_its_own_pattern_and_flags_todo_comments(self):
        source = "import re\npattern = r'\\\\b(TODO|FIXME|XXX)\\\\b'\n# TODO: replace temporary adapter\n"
        result = fix_coding_ai.review_source({
            "language": "python", "source": source, "file_manifest": ["review.py"]
        })
        markers = [x for x in result["findings"] if x["code"] == "UNRESOLVED_MARKER"]
        self.assertEqual(len(markers), 1)
        self.assertEqual(markers[0]["line"], 3)

    def test_clean_source_is_not_claimed_as_runtime_verified(self):
        result = fix_coding_ai.review_source({
            "language": "python", "source": "def add(a, b):\n    return a + b\n",
            "file_manifest": ["main.py"]
        })
        self.assertEqual(result["status"], "static_review_passed")
        self.assertIn("no code was executed", " ".join(result["limitations"]).lower())

    def test_rejects_path_traversal_in_manifest(self):
        with self.assertRaises(fix_coding_ai.FixCodingRequestError):
            fix_coding_ai.review_source({
                "language": "python", "source": "print('ok')\n",
                "file_manifest": ["../secrets.txt"]
            })

    def test_project_review_tracks_findings_by_file_and_preserves_handoff_gates(self):
        result = fix_coding_ai.review_project({
            "title": "Two-file project",
            "files": [
                {"path": "src/main.py", "source": "def run():\\n    pass\\n"},
                {"path": "config/settings.json", "source": "{bad json}"},
                {"path": "pyproject.toml", "source": "[project]\\nname = 'greenco'\\n"},
            ],
        })
        self.assertEqual(result["file_count"], 3)
        self.assertTrue(result["repair_required"])
        self.assertEqual(
            {item["file_path"] for item in result["findings"]},
            {"src/main.py", "config/settings.json"},
        )
        self.assertTrue(result["program_generation_handoff"]["requires_human_review"])
        self.assertFalse(result["program_generation_handoff"]["execution_authorized"])
        self.assertFalse(result["program_generation_handoff"]["deployment_authorized"])

    def test_project_review_rejects_traversal_duplicates_and_oversize(self):
        cases = [
            [{"path": "../outside.py", "source": "print('x')"}],
            [{"path": "same.py", "source": "print('x')"}, {"path": "same.py", "source": "print('y')"}],
            [{"path": "huge.py", "source": "x" * (fix_coding_ai.MAX_SOURCE_CHARS + 1)}],
        ]
        for files in cases:
            with self.subTest(files=len(files)):
                with self.assertRaises(fix_coding_ai.FixCodingRequestError):
                    fix_coding_ai.review_project({"files": files})

    def test_json_and_toml_parsers_report_invalid_documents(self):
        json_result = fix_coding_ai.review_source({"language": "json", "source": "{bad}"})
        toml_result = fix_coding_ai.review_source({"language": "toml", "source": "name = ["})
        self.assertEqual(json_result["findings"][0]["code"], "JSON_PARSE_ERROR")
        self.assertEqual(toml_result["findings"][0]["code"], "TOML_PARSE_ERROR")

    def test_rejects_unsupported_language(self):
        with self.assertRaises(fix_coding_ai.FixCodingRequestError):
            fix_coding_ai.review_source({"language": "rust", "source": "fn main() {}"})


if __name__ == "__main__":
    unittest.main()
