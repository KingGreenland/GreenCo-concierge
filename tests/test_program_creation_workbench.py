import unittest

from program_creation_workbench import (
    WorkbenchError, analyze_project_request, create_version_manifest,
    analyze_upgrade, parse_version,
)

class ProgramCreationWorkbenchTests(unittest.TestCase):
    def test_existing_program_creator_analyzes_demo_request(self):
        analysis = analyze_project_request({
            "title": "GreenCo Work Order Manager",
            "description": "Create a local workflow application to create, assign, track, and audit maintenance work orders.",
            "languages": ["Python"],
            "target_platforms": ["Linux", "Local SQLite"],
            "data_sensitivity": "internal",
            "constraints": ["Python standard library only", "No network access", "Use synthetic data in tests"],
        })
        self.assertEqual(analysis["request"]["category"], "workflow")
        self.assertEqual(analysis["plan"]["status"], "draft_for_review")
        self.assertFalse(analysis["provider_called"])
        self.assertFalse(analysis["execution_enabled"])

    def test_version_manifest_and_upgrade_analysis(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[1] / "examples/generated_programs/greenco_work_order_manager"
        v1_files = {
            "v1/__init__.py": (root / "v1/__init__.py").read_text(encoding="utf-8"),
            "v1/manager.py": (root / "v1/manager.py").read_text(encoding="utf-8"),
        }
        v2_files = {
            **v1_files,
            "v2/__init__.py": (root / "v2/__init__.py").read_text(encoding="utf-8"),
            "v2/manager.py": (root / "v2/manager.py").read_text(encoding="utf-8"),
        }
        plan = analyze_project_request({
            "description": "Create a workflow app to track maintenance work orders."
        })["plan"]
        v1 = create_version_manifest(
            project_id="greenco-work-order-manager", title="GreenCo Work Order Manager",
            version="1.0.0", files=v1_files, plan=plan,
        )
        v2 = create_version_manifest(
            project_id="greenco-work-order-manager", title="GreenCo Work Order Manager",
            version="1.1.0", parent_version="1.0.0", files=v2_files, plan=plan,
        )
        result = analyze_upgrade(v1, v2)
        self.assertEqual(result["change_level"], "minor")
        self.assertEqual(result["added_files"], ["v2/__init__.py", "v2/manager.py"])
        self.assertEqual(result["removed_files"], [])
        self.assertEqual(result["compatibility_assessment"], "candidate_backward_compatible")
        self.assertFalse(result["apply_performed"])
        self.assertEqual(v1["file_count"], 2)
        self.assertEqual(v2["file_count"], 4)
        self.assertNotEqual(v1["files"][1]["sha256"], "")

    def test_upgrade_rejects_wrong_project_and_nonincreasing_version(self):
        v1 = create_version_manifest(project_id="demo-app", title="Demo", version="1.0.0", files={"main.py": "pass"})
        other = create_version_manifest(project_id="other-app", title="Other", version="1.1.0", files={"main.py": "pass"})
        with self.assertRaises(WorkbenchError):
            analyze_upgrade(v1, other)
        same = create_version_manifest(project_id="demo-app", title="Demo", version="1.0.0", files={"main.py": "pass"})
        with self.assertRaises(WorkbenchError):
            analyze_upgrade(v1, same)

    def test_upgrade_requires_parent_lineage_and_valid_manifest_hashes(self):
        old = create_version_manifest(
            project_id="lineage-demo", title="Lineage Demo", version="1.0.0",
            files={"main.py": "print('v1')"},
        )
        orphan = create_version_manifest(
            project_id="lineage-demo", title="Lineage Demo", version="1.1.0",
            files={"main.py": "print('v2')"},
        )
        with self.assertRaises(WorkbenchError):
            analyze_upgrade(old, orphan)
        linked = create_version_manifest(
            project_id="lineage-demo", title="Lineage Demo", version="1.1.0",
            parent_version="1.0.0", files={"main.py": "print('v2')"},
        )
        linked["files"][0]["sha256"] = "not-a-sha256"
        with self.assertRaises(WorkbenchError):
            analyze_upgrade(old, linked)

    def test_manifest_rejects_path_traversal_and_oversized_content(self):
        with self.assertRaises(WorkbenchError):
            create_version_manifest(project_id="demo-app", title="Demo", version="1.0.0", files={"../escape.py": "pass"})
        with self.assertRaises(WorkbenchError):
            create_version_manifest(project_id="demo-app", title="Demo", version="1.0.0", files={"main.py": "x" * 1_000_001})

    def test_semantic_versions_are_validated(self):
        self.assertEqual(parse_version("2.3.4").text, "2.3.4")
        with self.assertRaises(WorkbenchError):
            parse_version("2.3")

if __name__ == "__main__":
    unittest.main()
