import unittest

import fix_coding_ai


class FixCodingAITests(unittest.TestCase):
    def test_self_report_registers_agent_before_queuing_status(self):
        from unittest.mock import patch
        import greenco_ai_registry
        import greenco_ai_self_reporting

        with patch.object(greenco_ai_registry, "ensure_schema") as ensure, \
             patch.object(greenco_ai_registry, "get_ai", return_value=None), \
             patch.object(greenco_ai_registry, "register_ai") as register, \
             patch.object(greenco_ai_self_reporting, "submit", return_value={"status": "queued"}) as submit:
            result = fix_coding_ai.self_report()

        self.assertEqual(result["status"], "queued")
        ensure.assert_called_once()
        self.assertEqual(register.call_args.args[0]["ai_id"], "greenco-fix-coding-ai")
        self.assertEqual(submit.call_args.args[0], "greenco-fix-coding-ai")
        self.assertEqual(submit.call_args.kwargs["registration"]["role"], "Code review and repair specialist")
        self.assertFalse(submit.call_args.kwargs["registration"]["capabilities"].count("production_deployment"))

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
        self.assertTrue(result["program_generation_handoff"]["repair_required"])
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

    def test_matrix_knowledge_outage_does_not_break_static_source_review(self):
        from unittest.mock import patch
        with patch(
            "greenco_agent_knowledge.draw_for_agent",
            side_effect=RuntimeError("Matrix temporarily unavailable"),
        ):
            result = fix_coding_ai.review_source({
                "language": "python",
                "source": "def add(a, b):\n    return a + b\n",
                "file_manifest": ["main.py"],
            })
        self.assertEqual(result["status"], "static_review_passed")
        context = result["program_generation_handoff"]["shared_knowledge_context"]
        self.assertEqual(context["knowledge_state"], "unavailable")
        self.assertEqual(context["error_code"], "RuntimeError")
        self.assertFalse(result["program_generation_handoff"]["execution_authorized"])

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
                {"path": "src/main.py", "source": "def run():\n    pass\n"},
                {"path": "config/settings.json", "source": "{bad json}"},
                {"path": "pyproject.toml", "source": "[project]\nname = 'greenco'\n"},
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



    def test_python_security_checks_flag_dynamic_execution_and_unsafe_deserialization(self):
        source = (
            "import os, pickle, subprocess, yaml\n"
            "exec(user_input)\n"
            "os.system(user_input)\n"
            "pickle.loads(blob)\n"
            "yaml.load(document)\n"
            "subprocess.run(command, shell=True)\n"
        )
        result = fix_coding_ai.review_source({
            "language": "python", "source": source, "file_manifest": ["unsafe.py"]
        })
        codes = {item["code"] for item in result["findings"]}
        self.assertTrue({
            "DYNAMIC_EXEC", "OS_COMMAND_EXECUTION", "UNSAFE_DESERIALIZATION",
            "UNSAFE_YAML_LOAD", "SHELL_TRUE"
        }.issubset(codes))
        self.assertEqual(result["status"], "repair_recommended")

    def test_heuristic_language_review_is_never_reported_as_fully_passed(self):
        result = fix_coding_ai.review_source({
            "language": "javascript",
            "source": "function add(a, b) { return a + b; }\n",
            "file_manifest": ["main.js"]
        })
        self.assertEqual(result["status"], "partial_static_review")
        self.assertEqual(result["validation_level"], "heuristic_only")

    def test_rejects_non_string_language_without_type_error(self):
        for language in ([], {}, 1, True):
            with self.subTest(language=language):
                with self.assertRaises(fix_coding_ai.FixCodingRequestError):
                    fix_coding_ai.review_source({
                        "language": language, "source": "print('ok')\n"
                    })

    def test_project_review_reports_parser_coverage(self):
        result = fix_coding_ai.review_project({
            "files": [
                {"path": "main.py", "source": "def add(a, b):\n    return a + b\n"},
                {"path": "main.js", "source": "function add(a, b) { return a + b; }\n"}
            ]
        })
        self.assertEqual(result["status"], "partial_static_review")
        self.assertEqual(result["validation_coverage"], {
            "parser_validated_files": 1, "heuristic_only_files": 1, "total_files": 2
        })

if __name__ == "__main__":
    unittest.main()
