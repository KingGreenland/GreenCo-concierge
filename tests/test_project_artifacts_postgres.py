"""PostgreSQL acceptance tests for versioned private project artifacts."""
import unittest
import uuid

import database
import member_projects
import project_artifacts
import project_files


@unittest.skipUnless(database.database_url(), "DATABASE_URL is not configured; run PostgreSQL integration CI")
class ProjectArtifactsPostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with database.connection() as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS member_accounts (member_id UUID PRIMARY KEY)")
        member_projects.initialize()
        project_artifacts.initialize()

    def setUp(self):
        self.member_a = str(uuid.uuid4())
        self.member_b = str(uuid.uuid4())
        with database.connection() as conn:
            conn.execute("DELETE FROM member_project_artifacts")
            conn.execute("DELETE FROM member_projects")
            conn.execute("DELETE FROM member_accounts")
            conn.execute("INSERT INTO member_accounts(member_id) VALUES (%s::uuid), (%s::uuid)",
                         (self.member_a, self.member_b))
        self.project = member_projects.create_project(self.member_a, {
            "title": "Artifact workspace", "description": "Versioned output and design files.",
            "category": "software",
        })

    def tearDown(self):
        with database.connection() as conn:
            conn.execute("DELETE FROM member_accounts WHERE member_id IN (%s::uuid, %s::uuid)",
                         (self.member_a, self.member_b))

    def test_artifact_versions_download_and_member_isolation(self):
        first = project_artifacts.create_artifact(
            self.member_a, self.project["project_id"], "main.py", b"print('version one')\n"
        )
        second = project_artifacts.create_artifact(
            self.member_a, self.project["project_id"], "main.py", b"print('version two')\n"
        )
        self.assertEqual(first["version"], 1)
        self.assertEqual(second["version"], 2)
        self.assertEqual(first["status"], "draft")
        self.assertEqual(first["artifact_type"], "code")
        self.assertFalse(first["ai_access"])
        self.assertEqual(project_artifacts.list_artifacts(self.member_b, self.project["project_id"]), None)
        self.assertIsNone(project_artifacts.get_artifact(self.member_b, self.project["project_id"], first["artifact_id"]))
        fetched = project_artifacts.get_artifact(self.member_a, self.project["project_id"], second["artifact_id"])
        self.assertEqual(fetched["content"], b"print('version two')\n")
        self.assertFalse(fetched["executable"])
        self.assertFalse(fetched["inline_preview"])
        self.assertEqual(fetched["security_status"], "unscanned")
        self.assertEqual(len(project_artifacts.list_artifacts(self.member_a, self.project["project_id"])), 2)

    def test_artifact_scan_queue_is_tenant_scoped_and_fail_closed(self):
        artifact = project_artifacts.create_artifact(
            self.member_a, self.project["project_id"], "scan-me.txt", b"safe test text"
        )
        claimed = project_artifacts.claim_scan_batch()
        self.assertEqual(len(claimed), 1)
        self.assertEqual(claimed[0]["artifact_id"], artifact["artifact_id"])
        self.assertEqual(claimed[0]["content"], b"safe test text")
        self.assertEqual(project_artifacts.claim_scan_batch(), [])
        self.assertTrue(project_artifacts.record_scan_result(
            artifact["artifact_id"], "clean", scanner_version="test-engine"
        ))
        clean = project_artifacts.get_artifact(
            self.member_a, self.project["project_id"], artifact["artifact_id"]
        )
        self.assertEqual(clean["security_status"], "clean")
        self.assertFalse(clean["ai_access"])
        self.assertFalse(clean["executable"])

    def test_rejected_artifact_is_not_downloadable(self):
        artifact = project_artifacts.create_artifact(
            self.member_a, self.project["project_id"], "bad.txt", b"test malware marker"
        )
        claimed = project_artifacts.claim_scan_batch()
        self.assertEqual(len(claimed), 1)
        self.assertTrue(project_artifacts.record_scan_result(
            artifact["artifact_id"], "rejected", scanner_version="test-engine",
            error_summary="Malware signature detected"
        ))
        self.assertIsNone(project_artifacts.get_artifact(
            self.member_a, self.project["project_id"], artifact["artifact_id"]
        ))
        listed = project_artifacts.list_artifacts(self.member_a, self.project["project_id"])
        self.assertEqual(listed[0]["security_status"], "rejected")

    def test_member_approval_and_delivery_are_explicit_and_ordered(self):
        artifact = project_artifacts.create_artifact(
            self.member_a, self.project["project_id"], "design.md", b"Initial design notes."
        )
        artifact_id = artifact["artifact_id"]
        with self.assertRaises(PermissionError):
            project_artifacts.set_artifact_status(
                self.member_a, self.project["project_id"], artifact_id, "approved"
            )
        # Approval requires a successful malware scan as well as explicit member consent.
        project_artifacts.claim_scan_batch()
        self.assertTrue(project_artifacts.record_scan_result(
            artifact_id, "clean", scanner_version="test-engine"
        ))
        self.assertTrue(project_artifacts.set_artifact_status(
            self.member_a, self.project["project_id"], artifact_id, "approved", member_approved=True
        ))
        self.assertTrue(project_artifacts.set_artifact_status(
            self.member_a, self.project["project_id"], artifact_id, "delivered", member_approved=True
        ))
        with self.assertRaises(ValueError):
            project_artifacts.set_artifact_status(
                self.member_a, self.project["project_id"], artifact_id, "rejected", member_approved=True
            )
        self.assertFalse(project_artifacts.delete_artifact(
            self.member_a, self.project["project_id"], artifact_id
        ))

    def test_owner_can_delete_draft_artifact_but_not_another_members_file(self):
        artifact = project_artifacts.create_artifact(
            self.member_a, self.project["project_id"], "draft.txt", b"Delete me."
        )
        artifact_id = artifact["artifact_id"]
        self.assertFalse(project_artifacts.delete_artifact(
            self.member_b, self.project["project_id"], artifact_id
        ))
        self.assertTrue(project_artifacts.delete_artifact(
            self.member_a, self.project["project_id"], artifact_id
        ))
        self.assertIsNone(project_artifacts.get_artifact(
            self.member_a, self.project["project_id"], artifact_id
        ))

    def test_additional_svg_and_cad_text_formats_are_accepted_as_attachments(self):
        svg = b"<svg xmlns='http://www.w3.org/2000/svg'><rect width='10' height='10'/></svg>"
        scad = b"cube([10,10,10]);\n"
        self.assertEqual(project_files.validate_upload("drawing.svg", svg)[0]["extension"], ".svg")
        self.assertEqual(project_files.validate_upload("part.scad", scad)[0]["extension"], ".scad")
        self.assertEqual(project_artifacts.create_artifact(
            self.member_a, self.project["project_id"], "drawing.svg", svg
        )["artifact_type"], "document")
        self.assertEqual(project_artifacts.create_artifact(
            self.member_a, self.project["project_id"], "part.scad", scad
        )["artifact_type"], "cad")

    def test_artifact_project_quota_is_checked_before_insert(self):
        original = project_artifacts.MAX_PROJECT_ARTIFACT_BYTES
        try:
            project_artifacts.MAX_PROJECT_ARTIFACT_BYTES = 5
            with self.assertRaises(project_files.ProjectFileError):
                project_artifacts.create_artifact(
                    self.member_a, self.project["project_id"], "large.txt", b"more than five bytes"
                )
        finally:
            project_artifacts.MAX_PROJECT_ARTIFACT_BYTES = original


if __name__ == "__main__":
    unittest.main()
