import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import greenco_program_workbench as workbench


class ProgramWorkbenchTests(unittest.TestCase):
    def _root(self, directory):
        root = Path(directory).resolve()
        (root / "src").mkdir(parents=True, exist_ok=True)
        return root

    def test_capabilities_are_explicitly_read_only(self):
        result = workbench.capabilities()
        self.assertIn("allowlisted_source_read", result["available"])
        self.assertIn("hash_pinned_change_proposals", result["available"])
        self.assertIn("repository_write", result["not_available"])
        self.assertFalse(result["repository_mutated"])
        self.assertFalse(result["execution_performed"])
        self.assertFalse(result["deployment_performed"])

    def test_inventory_and_source_read_are_hash_pinned(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            source = root / "src" / "main.py"
            source.write_text("VALUE = 7\n", encoding="utf-8")
            with patch.object(workbench, "TRUSTED_REPOSITORY_ROOT", root):
                inventory = workbench.inventory("greenco-program-creation-ai")
                result = workbench.read_source("greenco-program-creation-ai", "src/main.py")
        self.assertEqual(inventory["file_count"], 1)
        self.assertEqual(result["sha256"], hashlib.sha256(b"VALUE = 7\n").hexdigest())
        self.assertEqual(result["access"], "read_only")
        self.assertFalse(result["repository_mutated"])

    def test_private_paths_and_path_traversal_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            (root / "src" / "main.py").write_text("VALUE = 1\n", encoding="utf-8")
            (root / ".env").write_text("TOKEN=not-a-real-secret\n", encoding="utf-8")
            with patch.object(workbench, "TRUSTED_REPOSITORY_ROOT", root):
                with self.assertRaises(workbench.WorkbenchError):
                    workbench.read_source("greenco-librarian", "../outside.py")
                with self.assertRaises(workbench.WorkbenchError):
                    workbench.read_source("greenco-librarian", ".env")

    def test_embedded_credentials_are_blocked_from_source_reads_and_proposals(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            (root / "src" / "unsafe.py").write_text(
                'API_KEY = "sk-123456789012345678901234567890"\n', encoding="utf-8"
            )
            with patch.object(workbench, "TRUSTED_REPOSITORY_ROOT", root):
                with self.assertRaises(workbench.WorkbenchError):
                    workbench.read_source("greenco-fix-coding-ai", "src/unsafe.py")
                with self.assertRaises(workbench.WorkbenchError):
                    workbench.propose_changes("greenco-fix-coding-ai", [{
                        "path": "src/new.py",
                        "content": 'API_KEY = "sk-123456789012345678901234567890"\n',
                    }])

    def test_review_project_is_static_and_never_executes_or_mutates(self):
        result = workbench.review_project("greenco-fix-coding-ai", [{
            "path": "src/math_tool.py",
            "language": "python",
            "source": "def add(left, right):\n    return left + right\n",
        }])
        self.assertEqual(result["file_count"], 1)
        self.assertFalse(result["execution_performed"])
        self.assertFalse(result["deployment_performed"])
        self.assertFalse(result["repository_mutated"])

    def test_existing_file_proposal_requires_matching_hash_and_does_not_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            target = root / "src" / "main.py"
            original = "VALUE = 1\n"
            target.write_text(original, encoding="utf-8")
            digest = hashlib.sha256(original.encode("utf-8")).hexdigest()
            with patch.object(workbench, "TRUSTED_REPOSITORY_ROOT", root):
                proposal = workbench.propose_changes("greenco-program-creation-ai", [{
                    "path": "src/main.py",
                    "content": "VALUE = 2\n",
                    "expected_sha256": digest,
                }])
            self.assertEqual(proposal["status"], "proposal_only")
            self.assertTrue(proposal["requires_owner_review"])
            self.assertTrue(proposal["requires_tests_before_acceptance"])
            self.assertFalse(proposal["committed"])
            self.assertFalse(proposal["executed"])
            self.assertEqual(target.read_text(encoding="utf-8"), original)

    def test_stale_hash_and_duplicate_paths_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            (root / "src" / "main.py").write_text("VALUE = 1\n", encoding="utf-8")
            with patch.object(workbench, "TRUSTED_REPOSITORY_ROOT", root):
                with self.assertRaises(workbench.StaleSourceError):
                    workbench.propose_changes("greenco-program-creation-ai", [{
                        "path": "src/main.py",
                        "content": "VALUE = 2\n",
                        "expected_sha256": "0" * 64,
                    }])
                with self.assertRaises(workbench.WorkbenchError):
                    workbench.propose_changes("greenco-program-creation-ai", [
                        {"path": "src/new.py", "content": "VALUE = 1\n"},
                        {"path": "src/new.py", "content": "VALUE = 2\n"},
                    ])

    def test_new_file_proposal_requires_existing_parent_and_never_creates_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(tmp)
            with patch.object(workbench, "TRUSTED_REPOSITORY_ROOT", root):
                proposal = workbench.propose_changes("greenco-program-creation-ai", [{
                    "path": "src/new_module.py",
                    "content": "VALUE = 1\n",
                }])
                with self.assertRaises(workbench.WorkbenchError):
                    workbench.propose_changes("greenco-program-creation-ai", [{
                        "path": "missing/new_module.py",
                        "content": "VALUE = 1\n",
                    }])
            self.assertEqual(proposal["files"][0]["operation"], "create")
            self.assertFalse((root / "src" / "new_module.py").exists())
            self.assertFalse(proposal["repository_mutated"])

    def test_workbench_rejects_untrusted_repository_roots(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(workbench.WorkbenchError):
                workbench.inventory("greenco-program-creation-ai", repository_root=tmp)


if __name__ == "__main__":
    unittest.main()
