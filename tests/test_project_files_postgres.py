"""PostgreSQL integration tests for private project attachment ownership."""
import unittest
import uuid

import database
import member_projects
import project_files
import sandbox_jobs
import delivery_manifests


@unittest.skipUnless(database.database_url(), "DATABASE_URL is not configured; run the PostgreSQL integration job")
class ProjectFilePostgresIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with database.connection() as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS member_accounts (member_id UUID PRIMARY KEY)")
        member_projects.initialize()
        project_files.initialize()
        sandbox_jobs.initialize()
        delivery_manifests.initialize()

    def setUp(self):
        self.member_a = str(uuid.uuid4())
        self.member_b = str(uuid.uuid4())
        with database.connection() as conn:
            conn.execute("DELETE FROM member_sandbox_jobs")
            conn.execute("DELETE FROM member_project_deliveries")
            conn.execute("DELETE FROM member_project_files")
            conn.execute("DELETE FROM member_projects")
            conn.execute("DELETE FROM member_accounts")
            conn.execute("INSERT INTO member_accounts(member_id) VALUES (%s), (%s)",
                         (self.member_a, self.member_b))
        self.project = member_projects.create_project(self.member_a, {
            "title": "Design brief", "description": "A private project for file intake.",
            "category": "design",
        })

    def test_file_storage_download_and_delete_are_member_scoped(self):
        stored = project_files.store_file(
            self.member_a, self.project["project_id"], "brief.txt",
            b"Create a simple product design.", "application/x-unknown",
        )
        self.assertEqual(stored["scan_status"], "quarantined")
        self.assertFalse(stored["ai_access"])
        self.assertEqual(len(project_files.list_files(self.member_a, self.project["project_id"])), 1)
        self.assertEqual(project_files.list_files(self.member_b, self.project["project_id"]), None)
        self.assertIsNone(project_files.get_file(self.member_b, self.project["project_id"], stored["file_id"]))
        fetched = project_files.get_file(self.member_a, self.project["project_id"], stored["file_id"])
        self.assertEqual(fetched["content"], b"Create a simple product design.")
        self.assertEqual(fetched["sha256"], stored["sha256"])
        self.assertFalse(project_files.delete_file(self.member_b, self.project["project_id"], stored["file_id"]))
        self.assertTrue(project_files.delete_file(self.member_a, self.project["project_id"], stored["file_id"]))
        self.assertEqual(project_files.list_files(self.member_a, self.project["project_id"]), [])

    def test_scan_queue_and_clean_only_ai_file_access(self):
        stored = project_files.store_file(
            self.member_a, self.project["project_id"], "spec.txt", b"Build a safe tool."
        )
        self.assertIsNone(project_files.get_ai_eligible_file(
            self.member_a, self.project["project_id"], stored["file_id"]
        ))
        claimed = project_files.claim_scan_batch(limit=10)
        self.assertEqual(len(claimed), 1)
        self.assertEqual(claimed[0]["file_id"], stored["file_id"])
        self.assertEqual(claimed[0]["content"], b"Build a safe tool.")
        self.assertTrue(project_files.record_scan_result(
            stored["file_id"], "clean", scanner_version="ClamAV test"
        ))
        eligible = project_files.get_ai_eligible_file(
            self.member_a, self.project["project_id"], stored["file_id"]
        )
        self.assertEqual(eligible["content"], b"Build a safe tool.")
        self.assertEqual(eligible["scan_status"], "clean")

    def test_rejected_file_never_becomes_ai_eligible(self):
        stored = project_files.store_file(
            self.member_a, self.project["project_id"], "unsafe.txt", b"Do not process."
        )
        claimed = project_files.claim_scan_batch(limit=10)
        self.assertEqual(len(claimed), 1)
        self.assertTrue(project_files.record_scan_result(
            stored["file_id"], "rejected", scanner_version="ClamAV test",
            error_summary="Malware signature detected",
        ))
        self.assertIsNone(project_files.get_ai_eligible_file(
            self.member_a, self.project["project_id"], stored["file_id"]
        ))

    def test_storage_quota_is_checked_before_insert(self):
        original = project_files.MAX_PROJECT_BYTES
        try:
            project_files.MAX_PROJECT_BYTES = 5
            with self.assertRaises(project_files.ProjectFileError):
                project_files.store_file(
                    self.member_a, self.project["project_id"], "brief.txt", b"more than five bytes"
                )
        finally:
            project_files.MAX_PROJECT_BYTES = original


if __name__ == "__main__":
    unittest.main()
