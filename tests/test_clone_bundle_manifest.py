import json
import re
import tempfile
import unittest
from pathlib import Path

import scripts.verify_clone_bundle as verifier


ROOT = Path(__file__).resolve().parents[1]


class CloneBundleManifestTests(unittest.TestCase):
    def test_current_clone_source_bundle_integrity(self):
        report = verifier.verify_bundle(ROOT)
        self.assertTrue(report["integrity_passed"], report["errors"])
        self.assertFalse(report["release_ready"])
        self.assertGreaterEqual(report["verified_file_count"], 30)
        self.assertFalse(report["network_accessed"])
        self.assertFalse(report["database_accessed"])
        self.assertFalse(report["secrets_read"])
        self.assertFalse(report["project_code_executed"])
        self.assertFalse(report["repository_mutated"])
        self.assertIn("bundle_integrity_is_not_clean_install_or_runtime_acceptance", report["warnings"])

    def test_portable_manifest_tracks_the_active_clone_feature_branch(self):
        manifest = json.loads((ROOT / "CLONE_RUNTIME_MANIFEST.json").read_text(encoding="utf-8"))
        self.assertEqual(
            manifest["source_branch"],
            "feature/clone-gate-audit-register-2026-12-11",
        )
        self.assertIn("docs/CLONE_FULL_PROGRAM_AUDIT_2026-12-11.md", manifest["required_files"])
        self.assertIn("tests/test_clone_chat_routing.py", manifest["required_files"])
        self.assertIn("tests/test_librarian_connection_checker.py", manifest["required_files"])

    def test_manifest_includes_every_local_app_import(self):
        app_source = (ROOT / "app.py").read_text(encoding="utf-8")
        manifest = json.loads((ROOT / "CLONE_RUNTIME_MANIFEST.json").read_text(encoding="utf-8"))
        required = set(manifest["required_files"])
        imported = set(re.findall(r"^\s*(?:import|from)\s+([A-Za-z_][A-Za-z0-9_]*)", app_source, flags=re.MULTILINE))
        local_modules = set()
        for name in imported:
            module_file = ROOT / (name + ".py")
            package_file = ROOT / name / "__init__.py"
            if module_file.is_file():
                local_modules.add(module_file.relative_to(ROOT).as_posix())
            elif package_file.is_file():
                local_modules.add(package_file.relative_to(ROOT).as_posix())
        self.assertTrue(local_modules, "Expected app.py to have local Python modules")
        self.assertEqual(local_modules - required, set())

    def test_manifest_includes_transitive_local_python_imports(self):
        manifest = json.loads((ROOT / "CLONE_RUNTIME_MANIFEST.json").read_text(encoding="utf-8"))
        required = set(manifest["required_files"])
        missing = set()
        for relative in required:
            if not relative.endswith(".py"):
                continue
            source_path = ROOT / relative
            if not source_path.is_file():
                continue
            source = source_path.read_text(encoding="utf-8")
            imported = re.findall(
                r"^\s*(?:import|from)\s+([A-Za-z_][A-Za-z0-9_]*)",
                source, flags=re.MULTILINE,
            )
            for name in imported:
                # Master Control is imported only by the non-Clone branch of
                # Conversation AI and must remain excluded from the Clone bundle.
                if manifest.get("service_scope") == "clone" and name == "greenco_master_control":
                    continue
                module_file = ROOT / (name + ".py")
                package_file = ROOT / name / "__init__.py"
                if module_file.is_file():
                    target = module_file.relative_to(ROOT).as_posix()
                elif package_file.is_file():
                    target = package_file.relative_to(ROOT).as_posix()
                else:
                    continue
                if target not in required:
                    missing.add(relative + " -> " + target)
        self.assertEqual(missing, set())

    def test_path_policy_rejects_traversal_secrets_and_private_data(self):
        for value in ("../app.py", "/etc/passwd", "C:/Windows/win.ini",
                      ".env", "secrets/key.py", "data/customer.json",
                      "private/owner.md", "keys/private.pem", ".pytest_cache/results.json", "member_data/users.json", "database_backups/prod.sql", "backups/clone.db"):
            with self.subTest(path=value):
                self.assertIsNone(verifier._safe_relative_path(value))

    def test_path_policy_accepts_the_pinned_runtime_file(self):
        self.assertEqual(verifier._safe_relative_path(".python-version"), ".python-version")

    def test_path_policy_accepts_github_workflow_sources(self):
        self.assertEqual(
            verifier._safe_relative_path(".github/workflows/tests.yml"),
            ".github/workflows/tests.yml",
        )

    def test_missing_required_file_fails_integrity(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".python-version").write_text("3.12.10\n", encoding="utf-8")
            (root / "requirements.txt").write_text("render==1.13.0\n", encoding="utf-8")
            manifest = {
                "schema_version": verifier.SCHEMA_VERSION,
                "service_scope": "clone",
                "entrypoint": "app.py",
                "required_files": ["missing.py"],
                "python_runtime": {
                    "recommended": "3.12.10",
                    "minimum": "3.11",
                    "version_file": ".python-version",
                },
                "dependency_manifest": "requirements.txt",
                "required_dependency_pins": {"render": "1.13.0"},
                "authority": {
                    "no_master_fallback": True,
                    "master_resources_included": False,
                    "secrets_included": False,
                    "production_deployment_authorized": False,
                    "paid_infrastructure_authorized": False,
                },
                "portability": {},
            }
            manifest_path = root / "CLONE_RUNTIME_MANIFEST.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            report = verifier.verify_bundle(root)
            self.assertFalse(report["integrity_passed"])
            self.assertIn("required_files_missing_or_unsafe", report["errors"])

    def test_portable_verifier_is_registered_in_site_test_catalog(self):
        import internal_test_system
        component = next(
            item for item in internal_test_system.COMPONENTS
            if item["id"] == "clone_portable_bundle"
        )
        self.assertEqual(component["module"], "scripts/verify_clone_bundle.py")
        self.assertEqual(component["safe_tests"], ["static", "synthetic"])
        self.assertEqual(component["protected_tests"], [])

    def test_malformed_manifest_sections_fail_closed_without_crashing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = {
                "schema_version": verifier.SCHEMA_VERSION,
                "service_scope": "clone",
                "entrypoint": "app.py",
                "required_files": ["missing.py"],
                "authority": ["not-an-object"],
                "python_runtime": ["not-an-object"],
                "required_dependency_pins": ["not-an-object"],
                "portability": ["not-an-object"],
            }
            (root / "CLONE_RUNTIME_MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")
            report = verifier.verify_bundle(root)
            self.assertFalse(report["integrity_passed"])
            self.assertIn("authority_section_invalid", report["errors"])
            self.assertIn("python_runtime_section_invalid", report["errors"])
            self.assertIn("dependency_pins_section_invalid", report["errors"])
            self.assertIn("portability_section_invalid", report["errors"])

    def test_passed_acceptance_without_evidence_cannot_make_bundle_release_ready(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".python-version").write_text("3.12.10\n", encoding="utf-8")
            (root / "requirements.txt").write_text("render==1.13.0\n", encoding="utf-8")
            (root / "app.py").write_text("# synthetic entrypoint\n", encoding="utf-8")
            manifest = {
                "schema_version": verifier.SCHEMA_VERSION,
                "service_scope": "clone",
                "entrypoint": "app.py",
                "required_files": [".python-version", "requirements.txt", "app.py"],
                "python_runtime": {
                    "recommended": "3.12.10",
                    "minimum": "3.11",
                    "version_file": ".python-version",
                },
                "dependency_manifest": "requirements.txt",
                "required_dependency_pins": {"render": "1.13.0"},
                "authority": {
                    "no_master_fallback": True,
                    "master_resources_included": False,
                    "secrets_included": False,
                    "repository_mutation_by_workbench": False,
                    "code_execution_by_workbench": False,
                    "production_deployment_authorized": False,
                    "paid_infrastructure_authorized": False,
                    "public_release_authorized": False,
                },
                "portability": {
                    "clean_install_test": "passed",
                    "full_test_suite": "passed",
                    "runtime_acceptance": "passed",
                    "evidence_refs": {},
                },
            }
            (root / "CLONE_RUNTIME_MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")
            report = verifier.verify_bundle(root)
            self.assertFalse(report["integrity_passed"])
            self.assertFalse(report["release_ready"])
            self.assertIn("acceptance_evidence_missing:clean_install_test", report["errors"])

    def test_bundle_integrity_rejects_embedded_credentials_in_required_source(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".python-version").write_text("3.12.10\n", encoding="utf-8")
            (root / "requirements.txt").write_text("render==1.13.0\n", encoding="utf-8")
            (root / "app.py").write_text(
                "OPENAI_API_KEY = '" + "sk-" + ("x" * 40) + "'\n",
                encoding="utf-8",
            )
            manifest = {
                "schema_version": verifier.SCHEMA_VERSION,
                "service_scope": "clone",
                "entrypoint": "app.py",
                "required_files": [".python-version", "requirements.txt", "app.py"],
                "python_runtime": {
                    "recommended": "3.12.10",
                    "minimum": "3.11",
                    "version_file": ".python-version",
                },
                "dependency_manifest": "requirements.txt",
                "required_dependency_pins": {"render": "1.13.0"},
                "authority": {
                    "no_master_fallback": True,
                    "master_resources_included": False,
                    "secrets_included": False,
                    "repository_mutation_by_workbench": False,
                    "code_execution_by_workbench": False,
                    "production_deployment_authorized": False,
                    "paid_infrastructure_authorized": False,
                    "public_release_authorized": False,
                },
                "portability": {},
            }
            (root / "CLONE_RUNTIME_MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")
            report = verifier.verify_bundle(root)
            self.assertFalse(report["integrity_passed"])
            self.assertIn("embedded_credential_detected:app.py", report["errors"])

    def test_bundle_verifier_enforces_per_file_size_budget(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".python-version").write_text("3.12.10\n", encoding="utf-8")
            (root / "requirements.txt").write_text("render==1.13.0\n", encoding="utf-8")
            (root / "app.py").write_text("x" * 20, encoding="utf-8")
            manifest = {
                "schema_version": verifier.SCHEMA_VERSION,
                "service_scope": "clone",
                "entrypoint": "app.py",
                "required_files": ["app.py"],
                "python_runtime": {
                    "recommended": "3.12.10",
                    "minimum": "3.11",
                    "version_file": ".python-version",
                },
                "dependency_manifest": "requirements.txt",
                "required_dependency_pins": {"render": "1.13.0"},
                "authority": {
                    "no_master_fallback": True,
                    "master_resources_included": False,
                    "secrets_included": False,
                    "repository_mutation_by_workbench": False,
                    "code_execution_by_workbench": False,
                    "production_deployment_authorized": False,
                    "paid_infrastructure_authorized": False,
                    "public_release_authorized": False,
                },
                "portability": {},
            }
            (root / "CLONE_RUNTIME_MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")
            with patch.object(verifier, "MAX_REQUIRED_FILE_BYTES", 10):
                report = verifier.verify_bundle(root)
            self.assertFalse(report["integrity_passed"])
            self.assertIn("required_file_size_limit_exceeded:app.py", report["errors"])

    def test_portable_manifest_covers_all_clone_agent_modules_and_excludes_master_control(self):
        import app
        manifest = json.loads((ROOT / "CLONE_RUNTIME_MANIFEST.json").read_text(encoding="utf-8"))
        expected = {
            module_name + ".py"
            for module_name in app.CLONE_AGENT_MODULES.values()
            if module_name != "__main__"
        }
        self.assertTrue(expected.issubset(set(manifest["required_files"])))
        self.assertNotIn("greenco_master_control.py", manifest["required_files"])

    def test_portable_manifest_includes_curated_developer_knowledge_volume(self):
        manifest = json.loads((ROOT / "CLONE_RUNTIME_MANIFEST.json").read_text(encoding="utf-8"))
        knowledge = {
            path for path in manifest["required_files"]
            if path.startswith("knowledge/developer/") and path.endswith(".md")
        }
        self.assertGreaterEqual(len(knowledge), 48)
        self.assertIn("knowledge/developer/english-language-foundation.md", knowledge)
        self.assertIn("knowledge/developer/python-engineering.md", knowledge)
        self.assertIn("knowledge/developer/modern-software-and-ai-coding.md", knowledge)
        self.assertIn("knowledge/developer/testing-debugging-and-reliability-foundations.md", knowledge)

    def test_manifest_exclusions_are_enforced_not_just_documented(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".python-version").write_text("3.12.10\n", encoding="utf-8")
            (root / "requirements.txt").write_text("render==1.13.0\n", encoding="utf-8")
            (root / "app.py").write_text("# synthetic\n", encoding="utf-8")
            (root / "render.yaml").write_text("services: []\n", encoding="utf-8")
            manifest = {
                "schema_version": verifier.SCHEMA_VERSION,
                "service_scope": "clone",
                "entrypoint": "app.py",
                "required_files": ["app.py", "render.yaml"],
                "excluded_paths": ["render.yaml"],
                "python_runtime": {
                    "recommended": "3.12.10",
                    "minimum": "3.11",
                    "version_file": ".python-version",
                },
                "dependency_manifest": "requirements.txt",
                "required_dependency_pins": {"render": "1.13.0"},
                "authority": {
                    "no_master_fallback": True,
                    "master_resources_included": False,
                    "secrets_included": False,
                    "repository_mutation_by_workbench": False,
                    "code_execution_by_workbench": False,
                    "production_deployment_authorized": False,
                    "paid_infrastructure_authorized": False,
                    "public_release_authorized": False,
                },
                "portability": {},
            }
            (root / "CLONE_RUNTIME_MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")
            report = verifier.verify_bundle(root)
            self.assertFalse(report["integrity_passed"])
            self.assertIn("required_file_matches_exclusion:render.yaml", report["errors"])


if __name__ == "__main__":
    unittest.main()
