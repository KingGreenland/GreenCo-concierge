"""PostgreSQL integration tests for isolated code validation job queue."""
import unittest
import uuid
from unittest.mock import patch

import database
import member_projects
import project_jobs
import sandbox_runner


def sandbox_config():
    return sandbox_runner.SandboxConfig(
        enabled=True, provider_approved=True, spend_approved=True, worker_enabled=True,
        api_key="render-secret", workspace_id="tea-dc82m7mtlv9c73c8utug",
        group_id="sandbox-group-12345678", image_id="sbb-cph1rs3idesc73a2b2mg",
        plan="1c-2g", runtime_timeout_seconds=300,
        command_timeout_seconds=120, max_output_bytes=4096, max_concurrent_sandboxes=1,
    )


@unittest.skipUnless(database.database_url(), "DATABASE_URL is not configured; run PostgreSQL integration CI")
class ProjectJobsPostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with database.connection() as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS member_accounts (member_id UUID PRIMARY KEY)")
        member_projects.initialize()
        project_jobs.initialize()

    def setUp(self):
        self.member_id = str(uuid.uuid4())
        self.other_member = str(uuid.uuid4())
        with database.connection() as conn:
            conn.execute("INSERT INTO member_accounts(member_id) VALUES (%s::uuid), (%s::uuid)",
                         (self.member_id, self.other_member))
        self.project = member_projects.create_project(self.member_id, {
            "title": "Code project", "description": "Validate generated code in isolation.",
            "category": "software",
        })

    def tearDown(self):
        with database.connection() as conn:
            conn.execute("DELETE FROM member_accounts WHERE member_id IN (%s::uuid, %s::uuid)",
                         (self.member_id, self.other_member))

    def _create(self):
        with patch.object(sandbox_runner, "load_config", return_value=sandbox_config()), \
             patch.object(sandbox_runner, "validate_config", side_effect=lambda cfg, **kwargs: cfg), \
             patch.object(project_jobs, "worker_status", return_value={"ready": True}):
            return project_jobs.create_code_job(
                self.member_id, self.project["project_id"], "python_syntax",
                [{"path": "main.py", "content": "print('hello')"}],
            )

    def test_job_queue_is_member_scoped_and_lifecycle_is_durable(self):
        created = self._create()
        self.assertEqual(created["status"], "queued")
        self.assertIsNone(project_jobs.get_code_job(self.other_member, self.project["project_id"], created["job_id"]))
        self.assertIsNone(project_jobs.list_code_jobs(self.other_member, self.project["project_id"]))

        job = project_jobs.claim_next_job("test-worker-1")
        self.assertEqual(job["job_id"], created["job_id"])
        self.assertEqual(job["request_json"]["job_type"], "python_syntax")
        self.assertEqual(job["attempt_count"], 1)
        self.assertIsNone(project_jobs.claim_next_job("test-worker-2"))

        result = {"passed": True, "exit_code": 0, "stdout": "compiled"}
        self.assertFalse(project_jobs.finish_job(created["job_id"], "succeeded", result=result, sandbox_id="sbx-test", worker_id="stale-worker"))
        self.assertTrue(project_jobs.finish_job(created["job_id"], "succeeded", result=result, sandbox_id="sbx-test", worker_id="test-worker-1"))
        fetched = project_jobs.get_code_job(self.member_id, self.project["project_id"], created["job_id"])
        self.assertEqual(fetched["status"], "succeeded")
        self.assertEqual(fetched["result_json"], result)
        self.assertEqual(fetched["sandbox_id"], "sbx-test")
        self.assertFalse(project_jobs.delete_code_job(self.other_member, self.project["project_id"], created["job_id"]))
        self.assertTrue(project_jobs.delete_code_job(self.member_id, self.project["project_id"], created["job_id"]))
        self.assertIsNone(project_jobs.get_code_job(self.member_id, self.project["project_id"], created["job_id"]))

    def test_jobs_are_not_queued_when_worker_heartbeat_is_stale(self):
        with patch.object(sandbox_runner, "load_config", return_value=sandbox_config()), \
             patch.object(sandbox_runner, "validate_config", side_effect=lambda cfg, **kwargs: cfg), \
             patch.object(project_jobs, "worker_status", return_value={"ready": False}):
            with self.assertRaises(sandbox_runner.SandboxDisabled):
                project_jobs.create_code_job(
                    self.member_id, self.project["project_id"], "python_syntax",
                    [{"path": "main.py", "content": "print('hello')"}],
                )
        self.assertEqual(project_jobs.list_code_jobs(self.member_id, self.project["project_id"]), [])

    def test_queued_job_can_be_canceled_by_its_owner_only(self):
        created = self._create()
        self.assertFalse(project_jobs.cancel_code_job(self.other_member, self.project["project_id"], created["job_id"]))
        self.assertTrue(project_jobs.cancel_code_job(self.member_id, self.project["project_id"], created["job_id"]))
        fetched = project_jobs.get_code_job(self.member_id, self.project["project_id"], created["job_id"])
        self.assertEqual(fetched["status"], "canceled")
        self.assertIsNone(project_jobs.claim_next_job("test-worker"))

    def test_worker_heartbeat_controls_queue_readiness(self):
        self.assertFalse(project_jobs.worker_status()["ready"])
        project_jobs.record_worker_heartbeat("sandbox-worker-test", "ready")
        status = project_jobs.worker_status()
        self.assertTrue(status["ready"])
        self.assertEqual(status["worker_id"], "sandbox-worker-test")
        project_jobs.record_worker_heartbeat("sandbox-worker-test", "stopping")
        self.assertFalse(project_jobs.worker_status()["ready"])

    def test_expired_worker_lease_requeues_once_then_fails_closed(self):
        created = self._create()
        first = project_jobs.claim_next_job("worker-one")
        self.assertEqual(first["attempt_count"], 1)
        with database.connection() as conn:
            conn.execute("""
                UPDATE member_project_code_jobs
                SET lease_expires_at=NOW() - INTERVAL '1 second'
                WHERE job_id=%s::uuid
            """, (created["job_id"],))
        second = project_jobs.claim_next_job("worker-two")
        self.assertEqual(second["job_id"], created["job_id"])
        self.assertEqual(second["attempt_count"], 2)
        with database.connection() as conn:
            conn.execute("""
                UPDATE member_project_code_jobs
                SET lease_expires_at=NOW() - INTERVAL '1 second'
                WHERE job_id=%s::uuid
            """, (created["job_id"],))
        self.assertIsNone(project_jobs.claim_next_job("worker-three"))
        fetched = project_jobs.get_code_job(self.member_id, self.project["project_id"], created["job_id"])
        self.assertEqual(fetched["status"], "failed")
        self.assertEqual(fetched["error_code"], "worker_lease_expired")


if __name__ == "__main__":
    unittest.main()
