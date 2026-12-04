"""PostgreSQL acceptance tests for durable, tenant-scoped sandbox jobs."""
import unittest
import uuid

import database
import delivery_manifests
import member_projects
import project_files
import sandbox_jobs


@unittest.skipUnless(database.database_url(), "DATABASE_URL is not configured; run the PostgreSQL integration job")
class SandboxJobsPostgresTests(unittest.TestCase):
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
            conn.execute("DELETE FROM member_project_file_scan_events")
            conn.execute("DELETE FROM member_project_files")
            conn.execute("DELETE FROM member_project_events")
            conn.execute("DELETE FROM member_projects")
            conn.execute("DELETE FROM member_accounts")
            conn.execute("INSERT INTO member_accounts(member_id) VALUES (%s), (%s)",
                         (self.member_a, self.member_b))
        self.project = member_projects.create_project(self.member_a, {
            "title": "Python test project",
            "description": "A member-owned project for isolated execution.",
            "category": "software",
        })

    def _approve_project(self):
        project_id = self.project["project_id"]
        for status in ("requirements", "research", "scoped", "awaiting_approval"):
            member_projects.transition_project(self.member_a, project_id, status)
        member_projects.transition_project(
            self.member_a, project_id, "approved", member_approved=True,
        )

    def _clean_python_file(self):
        stored = project_files.store_file(
            self.member_a, self.project["project_id"], "test_program.py",
            b"print('sandbox test')",
        )
        claimed = project_files.claim_scan_batch(limit=10)
        self.assertEqual(len(claimed), 1)
        self.assertTrue(project_files.record_scan_result(
            stored["file_id"], "clean", scanner_version="ClamAV integration fixture",
        ))
        return stored

    def test_job_requires_approved_project_and_clean_python_file(self):
        stored = self._clean_python_file()
        with self.assertRaises(sandbox_jobs.SandboxJobError):
            sandbox_jobs.create_job(
                self.member_a, self.project["project_id"], stored["file_id"],
            )
        self._approve_project()
        job = sandbox_jobs.create_job(
            self.member_a, self.project["project_id"], stored["file_id"],
        )
        self.assertEqual(job["status"], "queued")
        self.assertEqual(job["language"], "python")
        self.assertEqual(job["source_sha256"], stored["sha256"])
        self.assertNotIn("source", job)
        self.assertNotIn("stdout", job)

    def test_quarantined_or_non_python_files_are_not_executable(self):
        self._approve_project()
        stored = project_files.store_file(
            self.member_a, self.project["project_id"], "unsafe.py", b"print('not scanned')",
        )
        with self.assertRaises(sandbox_jobs.SandboxJobError):
            sandbox_jobs.create_job(
                self.member_a, self.project["project_id"], stored["file_id"],
            )
        claimed = project_files.claim_scan_batch(limit=10)
        self.assertEqual(len(claimed), 1)
        self.assertTrue(project_files.record_scan_result(
            stored["file_id"], "clean", scanner_version="ClamAV integration fixture",
        ))
        text_file = project_files.store_file(
            self.member_a, self.project["project_id"], "notes.txt", b"not python",
        )
        claimed = project_files.claim_scan_batch(limit=10)
        self.assertEqual(len(claimed), 1)
        self.assertTrue(project_files.record_scan_result(
            text_file["file_id"], "clean", scanner_version="ClamAV integration fixture",
        ))
        with self.assertRaises(sandbox_jobs.SandboxJobError):
            sandbox_jobs.create_job(
                self.member_a, self.project["project_id"], text_file["file_id"],
            )

    def test_job_updates_and_reads_are_tenant_scoped(self):
        self._approve_project()
        stored = self._clean_python_file()
        job = sandbox_jobs.create_job(
            self.member_a, self.project["project_id"], stored["file_id"],
        )
        self.assertIsNone(sandbox_jobs.get_job(
            self.member_b, self.project["project_id"], job["job_id"],
        ))
        self.assertIsNone(sandbox_jobs.list_jobs(
            self.member_b, self.project["project_id"],
        ))
        updated = sandbox_jobs.update_job(
            self.member_a, self.project["project_id"], job["job_id"],
            status="running", sandbox_id="sbx-integration-test",
        )
        self.assertEqual(updated["status"], "running")
        self.assertEqual(updated["sandbox_id"], "sbx-integration-test")
        completed = sandbox_jobs.update_job(
            self.member_a, self.project["project_id"], job["job_id"],
            status="completed", sandbox_id="sbx-integration-test",
            exit_code=0, cleanup_confirmed=True,
        )
        self.assertEqual(completed["status"], "completed")
        self.assertTrue(completed["cleanup_confirmed"])
        self.assertEqual(len(sandbox_jobs.list_jobs(
            self.member_a, self.project["project_id"],
        )), 1)


if __name__ == "__main__":
    unittest.main()
