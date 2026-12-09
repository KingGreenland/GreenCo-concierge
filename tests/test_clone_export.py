import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import greenco_clone_export as clone_export


class CloneSourceExportTests(unittest.TestCase):
    def _package(self, root):
        (root / "config").mkdir(parents=True)
        (root / "website").mkdir()
        (root / "knowledge" / "languages").mkdir(parents=True)
        (root / "tests").mkdir()
        (root / "data" / "operations").mkdir(parents=True)
        manifest = {
            "schema_version": "1.0",
            "core_files": ["app.py"],
            "website_branch_assets": ["website/index.html"],
            "deployment_adapters": ["render.yaml"],
            "legacy_master_compatibility_modules": ["concierge_coordination_ai.py"],
            "knowledge_roots": ["knowledge/"],
        }
        (root / "config" / "clone-portability-manifest.json").write_text(
            json.dumps(manifest), encoding="utf-8"
        )
        for path, value in {
            "app.py": "clone source",
            "concierge_coordination_ai.py": "disabled compatibility stub",
            "website/index.html": "website client",
            "render.yaml": "services: []",
            "openapi-clone-interface.yaml": "openapi: 3.1.0",
            "knowledge/languages/en.md": "English source",
            "tests/test_sample.py": "test source",
            "data/operations/internal_progress.jsonl": '{"event":"local"}\n',
            ".env": "DATABASE_URL=do-not-export",
        }.items():
            (root / path).write_text(value, encoding="utf-8")

    def test_source_export_contains_checksums_and_never_exports_secrets_or_database(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "package"
            root.mkdir()
            self._package(root)
            output = Path(directory) / "clone-source.zip"
            env = {
                "GREENCO_CLONE_INTERNAL_MODE": "true",
                "GREENCO_CLONE_ID": "greenco-concierge-evolution-test",
                "GREENCO_INTERNAL_PROGRESS_LOG_PATH": "data/operations/internal_progress.jsonl",
            }
            result = clone_export.build_source_export(root, output, env)
            self.assertEqual(result["status"], "source_export_created")
            self.assertFalse(result["database_export_included"])
            self.assertFalse(result["secrets_included"])
            self.assertFalse(result["master_included"])
            self.assertTrue(result["legacy_master_compatibility_code_included"])
            with zipfile.ZipFile(output) as archive:
                names = set(archive.namelist())
                self.assertIn("app.py", names)
                self.assertIn("website/index.html", names)
                self.assertIn("knowledge/languages/en.md", names)
                self.assertIn("data/operations/internal_progress.jsonl", names)
                self.assertIn("EXPORT-MANIFEST.json", names)
                self.assertNotIn(".env", names)
                export_manifest = json.loads(archive.read("EXPORT-MANIFEST.json"))
                self.assertFalse(export_manifest["database_export_included"])
                self.assertTrue(export_manifest["legacy_master_compatibility_code_included"])
                self.assertNotIn("do-not-export", json.dumps(export_manifest))
                self.assertIn("app.py", export_manifest["sha256"])

    def test_export_requires_explicit_clone_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "package"
            root.mkdir()
            self._package(root)
            with self.assertRaisesRegex(clone_export.CloneExportError, "explicitly identified"):
                clone_export.build_source_export(root, Path(directory) / "out.zip", {})

    def test_export_rejects_output_inside_source_tree(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "package"
            root.mkdir()
            self._package(root)
            env = {
                "GREENCO_CLONE_INTERNAL_MODE": "true",
                "GREENCO_CLONE_ID": "greenco-concierge-evolution-test",
            }
            with self.assertRaisesRegex(clone_export.CloneExportError, "outside the source package"):
                clone_export.build_source_export(root, root / "out.zip", env)


if __name__ == "__main__":
    unittest.main()
