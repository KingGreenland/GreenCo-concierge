import json
import os
import time
import unittest

import database
import concierge_coordination_ai
import coordinator_governance


@unittest.skipUnless(os.environ.get("DATABASE_URL"), "PostgreSQL acceptance database is required")
class CoordinatorNetworkPostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        database.initialize()
        coordinator_governance.ensure_schema()

    def setUp(self):
        with database.connection() as conn:
            conn.execute("TRUNCATE concierge_coordinator_nodes CASCADE")

    def capacity(self, **updates):
        report = {
            "tested_capacity": 4,
            "active_workloads": 0,
            "queued_workloads": 0,
            "p95_latency_ms": 250,
            "success_rate": 0.995,
            "quality_score": 0.99,
            "error_rate": 0.005,
        }
        report.update(updates)
        return report

    def test_master_scales_routes_records_performance_and_accepts_remote_report(self):
        result = concierge_coordination_ai.receive_child_creation_request(
            "program_creation_ai",
            "software",
            "A measured specialist workload requires an isolated coordination lane.",
            self.capacity(),
            ["software", "code_review"],
        )
        self.assertEqual(result["originating_agent"], "program_creation_ai")
        self.assertEqual(result["status"], "created")
        child_id = result["coordinator"]["coordinator_id"]
        self.assertEqual(result["runtime_mode"], "logical_shared_process")
        self.assertEqual(result["activation_status"], "paused_pending_training_validation_and_master_commit")
        self.assertEqual(result["coordinator"]["status"], "paused")
        with database.connection() as conn:
            candidate = conn.execute(
                "SELECT status FROM concierge_coordinator_nodes WHERE coordinator_id=%s",
                (child_id,),
            ).fetchone()
        self.assertEqual(candidate["status"], "paused")

        committed = concierge_coordination_ai.commit_child_coordinator(
            child_id, "master_concierge", {
                "training_complete": True,
                "validation_suite_passed": True,
                "capacity_report": self.capacity(),
            }
        )
        self.assertEqual(committed["status"], "committed")
        self.assertEqual(committed["coordinator"]["status"], "active")

        network = concierge_coordination_ai.evaluate_coordination_network()
        self.assertEqual(network["coordinator_count"], 2)
        root_id = network["master_coordinator_id"]
        concierge_coordination_ai.record_coordinator_capacity(
            root_id, self.capacity(tested_capacity=1, active_workloads=1)
        )
        with database.connection() as conn:
            conn.execute(
                "UPDATE concierge_coordinator_nodes SET active_workloads=1 WHERE coordinator_id=%s",
                (root_id,),
            )

        assignment = coordinator_governance.configure_coordinator(
            child_id, 2, ["member-opaque-001"], ["software"]
        )
        self.assertEqual(assignment["max_active_workloads"], 2)

        first = concierge_coordination_ai.route_workload(
            "software", "code_review", member_id="member-opaque-001", workload_id="job-001"
        )
        second = concierge_coordination_ai.route_workload(
            "software", "code_review", member_id="member-opaque-001", workload_id="job-002"
        )
        third = concierge_coordination_ai.route_workload(
            "software", "code_review", member_id="member-opaque-001", workload_id="job-003"
        )
        self.assertTrue(first["assigned"])
        self.assertTrue(second["assigned"])
        self.assertFalse(third["assigned"])
        self.assertEqual(first["coordinator_id"], child_id)
        self.assertEqual(second["coordinator_id"], child_id)

        completion = concierge_coordination_ai.release_workload(
            first["lease_id"], "completed", quality_score=0.99, latency_ms=300
        )
        self.assertTrue(completion["recorded"])
        retry = concierge_coordination_ai.route_workload(
            "software", "code_review", member_id="member-opaque-001", workload_id="job-004"
        )
        self.assertTrue(retry["assigned"])
        self.assertEqual(retry["coordinator_id"], child_id)

        summary = coordinator_governance.performance_summary()
        self.assertEqual(summary["records"][0]["completed"], 1)

        credential = coordinator_governance.issue_remote_credential(child_id)
        token = credential["credential"]
        path = "/api/coordination/remote/" + child_id + "/report"
        raw_body = json.dumps({"metrics": self.capacity(tested_capacity=5)}, separators=(",", ":")).encode()
        timestamp = str(int(time.time()))
        nonce = "remote-report-nonce-0001"
        headers = {
            "Authorization": "Bearer " + token,
            "X-GreenCo-Timestamp": timestamp,
            "X-GreenCo-Nonce": nonce,
            "X-GreenCo-Signature": coordinator_governance.sign_remote_report(
                token, "POST", path, timestamp, nonce, raw_body
            ),
        }
        self.assertTrue(coordinator_governance.authenticate_remote_report(
            child_id, headers, "POST", path, raw_body
        ))
        updated = concierge_coordination_ai.record_coordinator_capacity(child_id, self.capacity(tested_capacity=5), remote_authenticated=True)
        self.assertEqual(updated["tested_capacity"], 5)
        self.assertEqual(updated["runtime_mode"], "remote_connected")


if __name__ == "__main__":
    unittest.main()
