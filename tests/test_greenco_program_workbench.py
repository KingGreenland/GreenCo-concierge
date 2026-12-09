import hashlib
import unittest
from pathlib import Path

import greenco_program_workbench as workbench


ROOT = Path(__file__).resolve().parents[1]


class ProgramWorkbenchTests(unittest.TestCase):
    def test_capabilities_are_explicitly_read_and_propose_only(self):
        result = workbench.capabilities()
        self.assertIn("bounded_source_inventory", result["available"])
        self.assertIn("repository_write", result["not_available"])
        self.assertFalse(result["repository_mutated"])
        self.assertFalse(result["execution_performed"])
        self.assertIn("durable_proposal_storage", result["not_available"])

    def test_inventory_is_clone_root_scoped_and_returns_hashes_not_source(self):
        result = workbench.inventory("greenco-program-creation-ai", ROOT)
        self.assertGreater(result["file_count"], 0)
        self.assertIn("greenco_program_workbench.py", [row["path"] for row in result["files"]])
        self.assertNotIn("render.yaml", [row["path"] for row in result["files"]])
        self.assertTrue(all("content" not in row for row in result["files"]))
        self.assertTrue(all(len(row["sha256"]) == 64 for row in result["files"]))
        self.assertFalse(result["repository_mutated"])

    def test_inventory_rejects_an_alternate_root(self):
        with self.assertRaises(workbench.WorkbenchError):
            workbench.inventory("greenco-librarian", Path("/tmp"))

    def test_read_source_returns_content_and_sha_for_allowlisted_file(self):
        result = workbench.read_source("greenco-fix-coding-ai", "greenco_program_workbench.py", ROOT)
        self.assertIn("Clone-only source inspection", result["content"])
        self.assertEqual(result["sha256"], hashlib.sha256(result["content"].encode("utf-8")).hexdigest())
        self.assertEqual(result["access"], "read_only")

    def test_read_source_blocks_traversal_hidden_and_sensitive_paths(self):
        for path in ("../app.py", ".env", "secrets/token.py", ".git/config", "app.exe", "/etc/passwd", "C:/Windows/win.ini"):
            with self.subTest(path=path), self.assertRaises(workbench.WorkbenchError):
                workbench.read_source("greenco-librarian", path, ROOT)


    def test_workbench_blocks_legacy_deployment_and_database_backup_files(self):
        for path in ("render.yaml", "scripts/postgres_backup.py", "backups/clone.db"):
            with self.subTest(path=path), self.assertRaises(workbench.WorkbenchError):
                workbench.read_source("greenco-librarian", path, ROOT)

    def test_review_project_uses_static_project_reviewer(self):
        result = workbench.review_project(
            "greenco-program-evolution-ai",
            [{"path": "src/example.py", "source": "def answer():\n    return 42\n"}],
            title="Synthetic project",
        )
        self.assertEqual(result["requested_by_agent"], "greenco-program-evolution-ai")
        self.assertEqual(result["file_count"], 1)
        self.assertFalse(result["execution_performed"])
        self.assertFalse(result["repository_mutated"])

    def test_review_project_rejects_unsafe_paths_and_duplicate_files(self):
        with self.assertRaises(workbench.WorkbenchError):
            workbench.review_project("greenco-librarian", [
                {"path": "../escape.py", "source": "print('x')"}
            ])
        with self.assertRaises(workbench.WorkbenchError):
            workbench.review_project("greenco-librarian", [
                {"path": "src/a.py", "source": "x = 1"},
                {"path": "src/a.py", "source": "x = 2"},
            ])

    def test_change_proposal_is_hash_pinned_and_does_not_write_repository(self):
        path = "greenco_program_workbench.py"
        target = ROOT / path
        original = target.read_bytes()
        original_hash = hashlib.sha256(original).hexdigest()
        proposed = original.decode("utf-8") + "\n# synthetic proposal fixture\n"
        result = workbench.propose_changes("greenco-program-creation-ai", [{
            "path": path,
            "expected_sha256": original_hash,
            "content": proposed,
        }], ROOT)
        self.assertEqual(result["status"], "proposal_only")
        self.assertTrue(result["requires_owner_review"])
        self.assertIn("synthetic proposal fixture", result["unified_diff"])
        self.assertEqual(hashlib.sha256(target.read_bytes()).hexdigest(), original_hash)
        self.assertFalse(result["repository_mutated"])
        self.assertFalse(result["committed"])
        self.assertFalse(result["executed"])
        self.assertFalse(result["deployed"])

    def test_stale_change_proposal_is_rejected(self):
        path = "greenco_program_workbench.py"
        target = ROOT / path
        proposed = target.read_text(encoding="utf-8") + "\n# stale proposal\n"
        with self.assertRaises(workbench.StaleSourceError):
            workbench.propose_changes("greenco-evolver", [{
                "path": path,
                "expected_sha256": "0" * 64,
                "content": proposed,
            }], ROOT)

    def test_new_file_proposal_requires_existing_parent_and_does_not_create_file(self):
        result = workbench.propose_changes("greenco-program-creation-ai", [{
            "path": "tests/proposed_synthetic_test.py",
            "content": "def test_placeholder():\n    assert True\n",
        }], ROOT)
        self.assertEqual(result["files"][0]["operation"], "create")
        self.assertFalse((ROOT / "tests/proposed_synthetic_test.py").exists())

    def test_agent_identity_is_attribution_not_privilege(self):
        with self.assertRaises(workbench.WorkbenchError):
            workbench.inventory("../owner", ROOT)

    def test_review_and_proposal_reject_embedded_credentials(self):
        with self.assertRaises(workbench.WorkbenchError):
            workbench.review_project("greenco-fix-coding-ai", [
                {"path": "src/config.py", "source": "password = '" + ("x" * 32) + "'\\n"}
            ])
        with self.assertRaises(workbench.WorkbenchError):
            workbench.propose_changes("greenco-fix-coding-ai", [{
                "path": "tests/new_safe_fixture.py",
                "content": "OPENAI_API_KEY = '" + "sk-" + ("x" * 40) + "'\\n",
            }], ROOT)

    def test_source_reader_blocks_files_with_embedded_credentials(self):
        import tempfile
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as directory:
            secret_file = Path(directory) / "source.py"
            secret_file.write_text("password = '" + ("x" * 32) + "'\\n", encoding="utf-8")
            with patch.object(workbench, "_safe_file", return_value=secret_file):
                with self.assertRaises(workbench.WorkbenchError):
                    workbench.read_source("greenco-librarian", "safe.py", ROOT)

    def test_workbench_is_registered_in_independent_test_catalog(self):
        import internal_test_system
        component = next(
            item for item in internal_test_system.COMPONENTS
            if item["id"] == "program_workbench"
        )
        self.assertEqual(component["module"], "greenco_program_workbench.py")
        self.assertEqual(component["safe_tests"], ["static", "synthetic"])
        self.assertEqual(component["protected_tests"], [])

    def test_review_project_enforces_aggregate_source_budget(self):
        files = [
            {"path": f"src/module_{index}.py", "source": "x" * 512000}
            for index in range(5)
        ]
        with self.assertRaises(workbench.WorkbenchError):
            workbench.review_project("greenco-program-creation-ai", files)


if __name__ == "__main__":
    unittest.main()
