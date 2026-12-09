import json
import tempfile
import unittest
from pathlib import Path

import greenco_portability


class ClonePortabilityTests(unittest.TestCase):
    def _package(self, root):
        (root / "config").mkdir(parents=True)
        (root / "knowledge").mkdir()
        manifest = {
            "schema_version": "1.0",
            "core_files": ["app.py", "database.py"],
            "knowledge_roots": ["knowledge/"],
            "website_branch_assets": ["index.html"],
            "deployment_adapters": ["render.yaml"],
            "legacy_master_compatibility_modules": ["concierge_coordination_ai.py"],
            "repository_checkout_required": True,
        }
        (root / "config" / "clone-portability-manifest.json").write_text(
            json.dumps(manifest), encoding="utf-8"
        )
        (root / "app.py").write_text("# app", encoding="utf-8")
        (root / "database.py").write_text("# db", encoding="utf-8")
        (root / "index.html").write_text("<main>site</main>", encoding="utf-8")
        (root / "render.yaml").write_text("services: []", encoding="utf-8")
        (root / "concierge_coordination_ai.py").write_text("# legacy compatibility", encoding="utf-8")

    def test_clone_identity_and_source_inventory_are_reported_without_secrets(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._package(root)
            env = {
                "GREENCO_CLONE_INTERNAL_MODE": "true",
                "GREENCO_CLONE_ID": greenco_portability.CLONE_ID,
                "DATABASE_URL": "postgres://secret-value",
                "GREENCO_CLONE_INTERFACE_TOKEN": "secret-token",
                "GREENCO_MATRIX_OWNER": "clone",
                "GREENCO_CLONE_MATRIX_ISOLATED": "false",
                "GREENCO_INTERNAL_PROGRESS_LOG_PATH": "/persistent/clone/progress.jsonl",
                "GREENCO_STORAGE_PERSISTENT": "false",
                "GREENCO_STORAGE_PERSISTENCE_VERIFIED": "false",
            }
            result = greenco_portability.inspect_package(root, env)
            self.assertTrue(result["source_inventory"]["complete"])
            self.assertTrue(result["runtime_identity"]["recognized"])
            self.assertFalse(result["migration_ready"])
            self.assertFalse(result["configuration"]["database_isolation_declared"])
            self.assertFalse(result["configuration"]["storage_persistent_declared"])
            self.assertFalse(result["configuration"]["storage_restart_verified"])
            self.assertTrue(any("isolation" in item.lower() for item in result["blockers"]))
            self.assertFalse(result["secret_values_returned"])
            serialized = json.dumps(result)
            self.assertNotIn("secret-value", serialized)
            self.assertNotIn("secret-token", serialized)

    def test_missing_website_or_compatibility_asset_fails_package_completeness(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._package(root)
            (root / "index.html").unlink()
            result = greenco_portability.inspect_package(root, {})
        self.assertFalse(result["source_inventory"]["complete"])
        self.assertIn("index.html", result["source_inventory"]["missing_website_branch_assets"])
        self.assertTrue(any("website branch assets" in item.lower() for item in result["blockers"]))

    def test_master_identity_overrides_clone_flags(self):
        env = {
            "RENDER_SERVICE_ID": greenco_portability.MASTER_RENDER_SERVICE_ID,
            "GREENCO_CLONE_INTERNAL_MODE": "true",
            "GREENCO_CLONE_ID": greenco_portability.CLONE_ID,
        }
        identity = greenco_portability._clone_identity_status(env)
        self.assertFalse(identity["recognized"])
        self.assertEqual(identity["scope"], "master")

    def test_missing_manifest_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            result = greenco_portability.inspect_package(directory, {})
        self.assertFalse(result["manifest_present"])
        self.assertFalse(result["migration_ready"])


if __name__ == "__main__":
    unittest.main()
