import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import scripts.build_clone_bundle as builder


ROOT = Path(__file__).resolve().parents[1]


class CloneBundleBuilderTests(unittest.TestCase):
    def test_builds_source_only_zip_from_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "clone-source.zip"
            report = builder.build_bundle(ROOT, output)
            self.assertTrue(output.is_file())
            self.assertTrue(report["integrity_passed"])
            self.assertFalse(report["release_ready"])
            self.assertFalse(report["secrets_included"])
            self.assertFalse(report["user_data_included"])
            self.assertFalse(report["database_contents_included"])
            self.assertFalse(report["repository_mutated"])
            self.assertEqual(report["bundle_sha256"], hashlib.sha256(output.read_bytes()).hexdigest())
            with zipfile.ZipFile(output) as archive:
                names = set(archive.namelist())
                manifest = json.loads(archive.read("CLONE_RUNTIME_MANIFEST.json"))
                self.assertTrue(set(manifest["required_files"]).issubset(names))
                self.assertIn("BUNDLE_BUILD_REPORT.json", names)
                self.assertFalse(any(name.startswith(("data/", "uploads/", ".git/")) for name in names))

    def test_refuses_to_write_bundle_inside_repository(self):
        with self.assertRaises(builder.BundleBuildError):
            builder.build_bundle(ROOT, ROOT / "unsafe-bundle.zip")

    def test_refuses_overwrite_without_explicit_permission(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "existing.zip"
            output.write_bytes(b"existing")
            with self.assertRaises(builder.BundleBuildError):
                builder.build_bundle(ROOT, output)
            self.assertEqual(output.read_bytes(), b"existing")

    def test_refuses_bundle_when_integrity_verification_fails(self):
        with patch.object(builder, "verify_bundle", return_value={
            "integrity_passed": False, "errors": ["synthetic_failure"]
        }):
            with self.assertRaises(builder.BundleBuildError):
                builder.build_bundle(ROOT, Path(tempfile.gettempdir()) / "blocked.zip")

    def test_packager_is_registered_in_site_test_catalog(self):
        import internal_test_system
        component = next(
            item for item in internal_test_system.COMPONENTS
            if item["id"] == "clone_bundle_packager"
        )
        self.assertEqual(component["module"], "scripts/build_clone_bundle.py")
        self.assertEqual(component["safe_tests"], ["static", "synthetic"])
        self.assertEqual(component["protected_tests"], [])

    def test_builder_rejects_source_changes_after_verification(self):
        report = builder.verify_bundle(ROOT)
        readme = next(item for item in report["verified_files"] if item["path"] == "README.md")
        readme["sha256"] = "0" * 64
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "changed-source.zip"
            with patch.object(builder, "verify_bundle", return_value=report):
                with self.assertRaisesRegex(builder.BundleBuildError, "changed after integrity verification"):
                    builder.build_bundle(ROOT, output)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
