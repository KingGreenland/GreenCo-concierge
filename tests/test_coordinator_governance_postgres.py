"""Real PostgreSQL integration tests for coordinator governance, leases, and health.

Run by the disposable PostgreSQL acceptance workflow. No production database is used.
"""
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor

import database
import coordinator_governance as governance


@unittest.skipUnless(database.database_url(), "DATABASE_URL is not configured; run the PostgreSQL integration job")
class CoordinatorGovernancePostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        database.initialize()
        governance.ensure_schema()

    def setUp(self):
        self.coordinator_ids = []

    def tearDown(self):
        if self.coordinator_ids:
            with database.connection() as conn:
                for coordinator_id in self.coordinator_ids:
                    conn.execute(
                        "DELETE FROM concierge_coordinator_nodes WHERE coordinator_id=%s",
                        (coordinator_id,),
                    )

    def create_node(self, domain="software", capacity=4, scopes=None):
        coordinator_id = str(uuid.uuid4())
        database.create_coordinator_node({
            "coordinator_id": coordinator_id,
            "display_name": "Postgres test coordinator",
            "domain": domain,
            "generation": 1,
            "tested_capacity": capacity,
            "assigned_scopes": scopes or ["code_review"],
            "created_by": "acceptance_test",
        })
        self.coordinator_ids.append(coordinator_id)
        return coordinator_id

    def test_assignment_lease_and_performance_persist_and_close_once(self):
        coordinator_id = self.create_node(capacity=3)
        governance.configure_coordinator(
            coordinator_id, 2, ["member-db-1"], ["software"]
        )
        assignment = governance.route_workload(
            "software", member_id="member-db-1", scope="code_review",
            workload_id="postgres-workload-1",
        )
        self.assertTrue(assignment["assigned"])
        self.assertTrue(assignment["master_retains_authority"])

        completed = governance.finish_workload(
            assignment["lease_id"], "completed", quality_score=0.99, latency_ms=42
        )
        duplicate = governance.finish_workload(
            assignment["lease_id"], "completed", quality_score=0.99, latency_ms=42
        )
        self.assertTrue(completed["recorded"])
        self.assertFalse(duplicate["recorded"])

        with database.connection() as conn:
            lease = conn.execute(
                "SELECT status FROM concierge_coordinator_workload_leases WHERE lease_id=%s",
                (assignment["lease_id"],),
            ).fetchone()
            performance = conn.execute(
                """SELECT COUNT(*) AS total, MAX(outcome) AS outcome
                   FROM concierge_coordinator_performance
                   WHERE coordinator_id=%s AND workload_id=%s""",
                (coordinator_id, "postgres-workload-1"),
            ).fetchone()
        self.assertEqual(lease["status"], "completed")
        self.assertEqual(performance["total"], 1)
        self.assertEqual(performance["outcome"], "completed")

    def test_member_scope_and_concurrent_capacity_are_enforced_in_postgres(self):
        coordinator_id = self.create_node(capacity=1)
        governance.configure_coordinator(
            coordinator_id, 1, ["member-db-allowed"], ["software"]
        )
        denied = governance.route_workload(
            "software", member_id="member-db-other", scope="code_review",
            workload_id="postgres-denied-user",
        )
        self.assertFalse(denied["assigned"])

        def reserve(index):
            return governance.route_workload(
                "software", member_id="member-db-allowed", scope="code_review",
                workload_id=f"postgres-race-{index}",
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(reserve, (1, 2)))
        self.assertEqual(sum(1 for item in results if item["assigned"]), 1)
        with database.connection() as conn:
            active = conn.execute(
                """SELECT COUNT(*) AS total FROM concierge_coordinator_workload_leases
                   WHERE coordinator_id=%s AND status='active' AND expires_at>NOW()""",
                (coordinator_id,),
            ).fetchone()["total"]
        self.assertEqual(active, 1)

    def test_low_quality_history_quarantines_coordinator_from_new_work(self):
        coordinator_id = self.create_node(capacity=12)
        governance.configure_coordinator(
            coordinator_id, 12, [], ["software"]
        )
        final_health = None
        for index in range(10):
            assignment = governance.route_workload(
                "software", member_id="member-db-quality", scope="code_review",
                workload_id=f"postgres-quality-{index}",
            )
            self.assertTrue(assignment["assigned"])
            outcome = "failed" if index == 9 else "completed"
            final_health = governance.finish_workload(
                assignment["lease_id"], outcome,
                quality_score=0.90, latency_ms=100 + index,
            )
        self.assertTrue(final_health["recorded"])
        self.assertTrue(final_health["health_update"]["updated"])
        self.assertEqual(final_health["health_update"]["status"], "degraded")

        blocked = governance.route_workload(
            "software", member_id="member-db-quality", scope="code_review",
            workload_id="postgres-after-quarantine",
        )
        self.assertFalse(blocked["assigned"])
        with database.connection() as conn:
            node = conn.execute(
                "SELECT status FROM concierge_coordinator_nodes WHERE coordinator_id=%s",
                (coordinator_id,),
            ).fetchone()
        self.assertEqual(node["status"], "degraded")

    def test_remote_credential_is_hashed_and_nonce_replay_is_rejected(self):
        import hashlib
        import time

        coordinator_id = self.create_node(capacity=2)
        issued = governance.issue_remote_credential(coordinator_id)
        token = issued["credential"]
        self.assertEqual(issued["credential_display"], "shown_once")
        self.assertTrue(token.startswith("gcn_"))

        with database.connection() as conn:
            stored = conn.execute(
                "SELECT token_sha256 FROM concierge_coordinator_credentials WHERE coordinator_id=%s",
                (coordinator_id,),
            ).fetchone()["token_sha256"]
        self.assertEqual(stored, hashlib.sha256(token.encode()).hexdigest())
        self.assertNotEqual(stored, token)

        path = f"/api/coordination/remote/{coordinator_id}/report"
        body = b'{"metrics":{"tested_capacity":2,"active_workloads":0,"queued_workloads":0,"p95_latency_ms":25,"success_rate":1.0,"quality_score":1.0,"error_rate":0.0,"status":"active"}}'
        timestamp = str(int(time.time()))
        nonce = "postgres_nonce_0123456789"
        signature = governance.sign_remote_report(token, "POST", path, timestamp, nonce, body)
        headers = {
            "Authorization": "Bearer " + token,
            "X-GreenCo-Timestamp": timestamp,
            "X-GreenCo-Nonce": nonce,
            "X-GreenCo-Signature": signature,
        }
        self.assertTrue(governance.authenticate_remote_report(
            coordinator_id, headers, "POST", path, body
        ))
        with self.assertRaises(PermissionError):
            governance.authenticate_remote_report(
                coordinator_id, headers, "POST", path, body
            )

        revoked = governance.revoke_remote_credential(coordinator_id)
        self.assertTrue(revoked["revoked"])
        self.assertEqual(revoked["status"], "revoked")
        next_timestamp = str(int(time.time()))
        next_nonce = "postgres_nonce_after_revoke"
        next_signature = governance.sign_remote_report(
            token, "POST", path, next_timestamp, next_nonce, body
        )
        revoked_headers = {
            "Authorization": "Bearer " + token,
            "X-GreenCo-Timestamp": next_timestamp,
            "X-GreenCo-Nonce": next_nonce,
            "X-GreenCo-Signature": next_signature,
        }
        with self.assertRaises(PermissionError):
            governance.authenticate_remote_report(
                coordinator_id, revoked_headers, "POST", path, body
            )


if __name__ == "__main__":
    unittest.main()
