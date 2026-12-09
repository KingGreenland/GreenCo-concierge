import ast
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
                "GREENCO_CLONE_DATABASE_NAME": "greenco_concierge_clone_db",
                "GREENCO_INTERNAL_PROGRESS_LOG_PATH": "/persistent/clone/progress.jsonl",
                "GREENCO_STORAGE_PERSISTENT": "false",
                "GREENCO_CLONE_PUBLIC_HOST": "greenco-concierge-evolution-test.onrender.com",
                "GREENCO_CLONE_ALLOWED_ORIGINS": "https://greenco-global-website-client.onrender.com",
                "GREENCO_STORAGE_PERSISTENCE_VERIFIED": "false",
            }
            result = greenco_portability.inspect_package(root, env)
            self.assertTrue(result["source_inventory"]["complete"])
            self.assertTrue(result["runtime_identity"]["recognized"])
            self.assertFalse(result["migration_ready"])
            self.assertFalse(result["configuration"]["database_isolation_declared"])
            self.assertTrue(result["configuration"]["clone_database_name_configured"])
            self.assertFalse(result["configuration"]["storage_persistent_declared"])
            self.assertFalse(result["configuration"]["storage_restart_verified"])
            self.assertTrue(result["configuration"]["public_host_ready"])
            self.assertTrue(result["configuration"]["website_origin_ready"])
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

    def test_repository_clone_package_manifest_resolves_all_required_files(self):
        root = Path(__file__).resolve().parents[1]
        result = greenco_portability.inspect_package(
            root,
            {
                "GREENCO_CLONE_INTERNAL_MODE": "true",
                "GREENCO_CLONE_ID": greenco_portability.CLONE_ID,
                "DATABASE_URL": "postgres://redacted-test",
                "GREENCO_CLONE_INTERFACE_TOKEN": "redacted-test-token",
                "GREENCO_MATRIX_OWNER": "clone",
                "GREENCO_CLONE_MATRIX_ISOLATED": "false",
                "GREENCO_CLONE_DATABASE_NAME": "greenco_concierge_clone_db",
                "GREENCO_INTERNAL_PROGRESS_LOG_PATH": "/clone/progress.jsonl",
                "GREENCO_STORAGE_PERSISTENT": "false",
                "GREENCO_STORAGE_PERSISTENCE_VERIFIED": "false",
                "GREENCO_CLONE_PUBLIC_HOST": "greenco-concierge-evolution-test.onrender.com",
                "GREENCO_CLONE_ALLOWED_ORIGINS": "https://greenco-global-website-client.onrender.com",
            },
        )
        self.assertTrue(result["manifest_present"])
        self.assertEqual(result["source_inventory"]["missing_files"], [])
        self.assertEqual(result["source_inventory"]["missing_website_branch_assets"], [])
        self.assertEqual(result["source_inventory"]["missing_deployment_adapters"], [])
        self.assertFalse(result["migration_ready"])

    def test_manifest_contains_transitive_local_python_imports(self):
        root = Path(__file__).resolve().parents[1]
        manifest = json.loads((root / "config/clone-portability-manifest.json").read_text(encoding="utf-8"))
        included = set(manifest["core_files"]) | set(manifest["legacy_master_compatibility_modules"])
        source_files = [root / item for item in included if item.endswith(".py") and (root / item).is_file()]
        missing = set()
        for source in source_files:
            tree = ast.parse(source.read_text(encoding="utf-8"), filename=str(source))
            for node in ast.walk(tree):
                module_names = []
                if isinstance(node, ast.Import):
                    module_names.extend(alias.name for alias in node.names)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    module_names.append(node.module)
                for module_name in module_names:
                    relative = module_name.replace(".", "/") + ".py"
                    package_init = module_name.replace(".", "/") + "/__init__.py"
                    if (root / relative).is_file() and relative not in included:
                        missing.add(relative)
                    elif (root / package_init).is_file() and package_init not in included:
                        missing.add(package_init)
        self.assertEqual(sorted(missing), [])

    def test_render_adapter_uses_dedicated_clone_database_and_closed_isolation_gate(self):
        root = Path(__file__).resolve().parents[1]
        render_config = (root / "render.yaml").read_text(encoding="utf-8")
        self.assertIn("branch: integration/clone-portable-brain-language-2026-12-08", render_config)
        self.assertIn("GREENCO_CLONE_MATRIX_ISOLATED", render_config)
        self.assertIn('value: "false"', render_config)
        self.assertIn("greenco-concierge-clone-db", render_config)
        self.assertIn("GREENCO_CLONE_DATABASE_NAME", render_config)
        self.assertIn("greenco_concierge_clone_db", render_config)
        self.assertNotIn("name: greenco-concierge-db", render_config)

    def test_docker_adapter_is_provider_neutral_and_excludes_secrets(self):
        root = Path(__file__).resolve().parents[1]
        dockerfile = (root / "Dockerfile").read_text(encoding="utf-8")
        dockerignore = (root / ".dockerignore").read_text(encoding="utf-8")
        self.assertIn("FROM python:3.12-slim", dockerfile)
        self.assertIn('CMD ["python", "app.py"]', dockerfile)
        self.assertIn("EXPOSE 10000", dockerfile)
        self.assertIn("USER appuser", dockerfile)
        self.assertIn(".env", dockerignore)
        self.assertIn("secrets/", dockerignore)
        self.assertIn("credentials/", dockerignore)
        self.assertNotIn("DATABASE_URL=", dockerfile)
        self.assertNotIn("GREENCO_CLONE_INTERFACE_TOKEN=", dockerfile)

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
