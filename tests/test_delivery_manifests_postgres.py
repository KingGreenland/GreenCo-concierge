"""PostgreSQL acceptance tests for member-reviewed delivery manifests."""
import unittest
import uuid

import database
import delivery_manifests
import member_projects
import project_files
import sandbox_jobs


@unittest.skipUnless(database.database_url(), "DATABASE_URL is not configured; run the PostgreSQL integration job")
class DeliveryManifestPostgresTests(unittest.TestCase):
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
            "title": "Software delivery",
            "description": "Prepare a tested project for member review.",
            "category": "software",
        })
        for status in ("requirements", "research", "scoped", "awaiting_approval"):
            member_projects.transition_project(self.member_a, self.project["project_id"], status)
        member_projects.transition_project(
            self.member_a, self.project["project_id"], "approved", member_approved=True,
        )
        member_projects.transition_project(self.member_a, self.project["project_id"], "building")
        member_projects.transition_project(self.member_a, self.project["project_id"], "testing")
        member_projects.transition_project(self.member_a, self.project["project_id"], "review")

    def _clean_file(self, filename, content):
        stored = project_files.store_file(
            self.member_a, self.project["project_id"], filename, content,
        )
        return stored

    def _mark_clean(self, files):
        claimed = project_files.claim_scan_batch(limit=20)
        self.assertEqual({item["file_id"] for item in claimed}, {item["file_id"] for item in files})
        for item in files:
            self.assertTrue(project_files.record_scan_result(
                item["file_id"], "clean", scanner_version="ClamAV delivery fixture",
            ))

    def _manifest(self, source, report):
        return {
            "title": "Inventory utility",
            "version": "1.0.0",
            "build_instructions": "No build step is required for this standard-library Python utility.",
            "run_instructions": "Run python program.py from the project directory.",
            "dependencies": [],
            "licenses": ["GreenCo original source; no third-party dependencies declared."],
            "tests": {
                "passed": 2, "failed": 0, "skipped": 0,
                "summary": "Two automated checks passed; no failures or skipped tests.",
            },
            "limitations": ["The program has not been deployed to production."],
            "change_log": ["Initial reviewed delivery candidate."],
            "acceptance_criteria": ["Source file is available.", "Automated tests pass."],
            "files": [
                {"file_id": source["file_id"], "sha256": source["sha256"], "role": "source"},
                {"file_id": report["file_id"], "sha256": report["sha256"], "role": "test_report"},
            ],
        }

    def test_delivery_requires_clean_files_and_complete_quality_manifest(self):
        source = self._clean_file("program.py", b"print('hello')")
        report = self._clean_file("test-report.txt", b"2 passed, 0 failed")
        with self.assertRaises(delivery_manifests.DeliveryManifestError):
            delivery_manifests.create_delivery(
                self.member_a, self.project["project_id"], self._manifest(source, report),
            )
        self._mark_clean([source, report])
        delivery = delivery_manifests.create_delivery(
            self.member_a, self.project["project_id"], self._manifest(source, report),
        )
        self.assertEqual(delivery["status"], "ready_for_review")
        self.assertEqual(len(delivery["manifest"]["files"]), 2)
        self.assertEqual(delivery["manifest"]["tests"]["failed"], 0)
        self.assertFalse(delivery["manifest"]["release_note"] == "")
        self.assertIsNone(delivery_manifests.get_delivery(
            self.member_b, self.project["project_id"], delivery["delivery_id"],
        ))

    def test_member_acceptance_is_explicit_and_marks_project_delivered(self):
        source = self._clean_file("program.py", b"print('hello')")
        report = self._clean_file("test-report.txt", b"2 passed, 0 failed")
        self._mark_clean([source, report])
        delivery = delivery_manifests.create_delivery(
            self.member_a, self.project["project_id"], self._manifest(source, report),
        )
        with self.assertRaises(delivery_manifests.DeliveryManifestError):
            delivery_manifests.accept_delivery(
                self.member_a, self.project["project_id"], delivery["delivery_id"],
                member_approved=False,
            )
        accepted = delivery_manifests.accept_delivery(
            self.member_a, self.project["project_id"], delivery["delivery_id"],
            member_approved=True,
        )
        self.assertEqual(accepted["status"], "accepted")
        self.assertEqual(
            member_projects.get_project(self.member_a, self.project["project_id"])["status"],
            "delivered",
        )

    def test_failing_tests_and_hash_mismatch_block_delivery(self):
        source = self._clean_file("program.py", b"print('hello')")
        report = self._clean_file("test-report.txt", b"1 passed, 1 failed")
        self._mark_clean([source, report])
        payload = self._manifest(source, report)
        payload["tests"]["failed"] = 1
        with self.assertRaises(delivery_manifests.DeliveryManifestError):
            delivery_manifests.create_delivery(self.member_a, self.project["project_id"], payload)
        payload = self._manifest(source, report)
        payload["files"][0]["sha256"] = "0" * 64
        with self.assertRaises(delivery_manifests.DeliveryManifestError):
            delivery_manifests.create_delivery(self.member_a, self.project["project_id"], payload)

    def test_delivery_versions_are_unique_and_lists_are_owner_scoped(self):
        source = self._clean_file("program.py", b"print('hello')")
        report = self._clean_file("test-report.txt", b"2 passed, 0 failed")
        self._mark_clean([source, report])
        payload = self._manifest(source, report)
        first = delivery_manifests.create_delivery(self.member_a, self.project["project_id"], payload)
        with self.assertRaises(delivery_manifests.DeliveryManifestError):
            delivery_manifests.create_delivery(self.member_a, self.project["project_id"], payload)
        self.assertEqual(len(delivery_manifests.list_deliveries(
            self.member_a, self.project["project_id"],
        )), 1)
        self.assertIsNone(delivery_manifests.list_deliveries(
            self.member_b, self.project["project_id"],
        ))
        self.assertEqual(first["status"], "ready_for_review")


if __name__ == "__main__":
    unittest.main()
