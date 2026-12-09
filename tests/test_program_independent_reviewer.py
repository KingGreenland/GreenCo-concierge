import unittest

import program_creation_workbench
import program_independent_reviewer as reviewer


class IndependentProjectReviewerTests(unittest.TestCase):
    def setUp(self):
        self.files = {
            "greenco_tool.py": "def greeting():\n    return 'hello'\n",
            "tests/test_greenco_tool.py": "import unittest\nfrom greenco_tool import greeting\n\nclass GreetingTests(unittest.TestCase):\n    def test_greeting(self):\n        self.assertEqual(greeting(), 'hello')\n",
        }
        self.manifest = program_creation_workbench.create_version_manifest(
            project_id="review-fixture",
            title="Review fixture",
            version="0.1.0",
            files=self.files,
        )

    def payload(self, **overrides):
        data = {
            "project_id": "review-fixture",
            "manifest": self.manifest,
            "files": self.files,
            "validation": {"passed": True, "evidence": ["sandbox test suite passed"]},
            "author_identity": "program_creation_engine",
            "reviewer_must_be_independent": True,
        }
        data.update(overrides)
        return data

    def test_clean_project_passes_independent_static_review(self):
        result = reviewer.review_candidate(self.payload())
        self.assertTrue(result["approved"])
        self.assertEqual(result["reviewer_id"], reviewer.REVIEWER_ID)
        self.assertTrue(result["manifest_verified"])
        self.assertFalse(result["runtime_correctness_certified"])
        self.assertTrue(result["human_release_approval_required"])

    def test_manifest_digest_mismatch_blocks_review(self):
        files = dict(self.files)
        files["greenco_tool.py"] = "def greeting():\n    return 'tampered'\n"
        result = reviewer.review_candidate(self.payload(files=files))
        self.assertFalse(result["approved"])
        self.assertIn("MANIFEST_DIGEST_MISMATCH", [item["code"] for item in result["findings"]])

    def test_dynamic_code_execution_is_rejected(self):
        files = dict(self.files)
        files["greenco_tool.py"] = "def greeting():\n    return eval('1 + 1')\n"
        manifest = program_creation_workbench.create_version_manifest(
            project_id="review-fixture", title="Review fixture", version="0.1.1",
            parent_version="0.1.0", files=files,
        )
        result = reviewer.review_candidate(self.payload(files=files, manifest=manifest))
        self.assertFalse(result["approved"])
        self.assertIn("DYNAMIC_CODE_EXECUTION", [item["code"] for item in result["findings"]])

    def test_python_syntax_error_is_rejected(self):
        files = dict(self.files)
        files["greenco_tool.py"] = "def greeting(:\n    return 'hello'\n"
        manifest = program_creation_workbench.create_version_manifest(
            project_id="review-fixture", title="Review fixture", version="0.1.1",
            parent_version="0.1.0", files=files,
        )
        result = reviewer.review_candidate(self.payload(files=files, manifest=manifest))
        self.assertFalse(result["approved"])
        self.assertIn("PYTHON_SYNTAX_ERROR", [item["code"] for item in result["findings"]])

    def test_missing_regression_suite_is_rejected(self):
        files = {"greenco_tool.py": "def greeting():\n    return 'hello'\n"}
        manifest = program_creation_workbench.create_version_manifest(
            project_id="review-fixture", title="Review fixture", version="0.1.1",
            parent_version="0.1.0", files=files,
        )
        result = reviewer.review_candidate(self.payload(files=files, manifest=manifest))
        self.assertFalse(result["approved"])
        self.assertIn("REGRESSION_TESTS_MISSING", [item["code"] for item in result["findings"]])

    def test_missing_validation_evidence_is_rejected(self):
        result = reviewer.review_candidate(self.payload(validation={"passed": True, "evidence": []}))
        self.assertFalse(result["approved"])
        self.assertIn("VALIDATION_EVIDENCE_MISSING", [item["code"] for item in result["findings"]])

    def test_author_cannot_act_as_independent_reviewer(self):
        with self.assertRaises(ValueError):
            reviewer.review_candidate(self.payload(author_identity=reviewer.REVIEWER_ID))

    def test_secret_like_assignment_is_rejected(self):
        files = dict(self.files)
        files["greenco_tool.py"] = "API_KEY = 'example-secret-value-123'\ndef greeting():\n    return 'hello'\n"
        manifest = program_creation_workbench.create_version_manifest(
            project_id="review-fixture", title="Review fixture", version="0.1.1",
            parent_version="0.1.0", files=files,
        )
        result = reviewer.review_candidate(self.payload(files=files, manifest=manifest))
        self.assertFalse(result["approved"])
        self.assertIn("POSSIBLE_HARDCODED_SECRET", [item["code"] for item in result["findings"]])


if __name__ == "__main__":
    unittest.main()
