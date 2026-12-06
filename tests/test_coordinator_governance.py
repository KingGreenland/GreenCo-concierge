import unittest
from contextlib import contextmanager
from unittest.mock import patch, MagicMock

import coordinator_governance as governance


class CoordinatorGovernanceTests(unittest.TestCase):
    def test_rejects_invalid_workload_ceiling(self):
        with self.assertRaises(governance.GovernanceError):
            governance.configure_coordinator("00000000-0000-0000-0000-000000000001", 0, [], ["software"])
        with self.assertRaises(governance.GovernanceError):
            governance.configure_coordinator("00000000-0000-0000-0000-000000000001", True, [], ["software"])

    def test_rejects_duplicate_or_malformed_user_assignments(self):
        with self.assertRaises(governance.GovernanceError):
            governance._string_list(["member-1", "member-1"], "assigned_user_ids")
        with self.assertRaises(governance.GovernanceError):
            governance._string_list([""], "assigned_user_ids")

    def test_rejects_email_as_member_assignment_and_unknown_domain(self):
        with self.assertRaises(governance.GovernanceError):
            governance._member_ids(["person@example.com"])
        with self.assertRaises(governance.GovernanceError):
            governance.configure_coordinator("00000000-0000-0000-0000-000000000001", 1, ["member-1"], ["unregistered_domain"])

    def test_rejects_invalid_coordinator_id(self):
        with self.assertRaises(governance.GovernanceError):
            governance._uuid("not-a-uuid", "coordinator_id")

    def test_configuration_is_bounded_by_tested_capacity(self):
        coordinator_id = "00000000-0000-0000-0000-000000000001"
        fake_conn = MagicMock()
        fake_conn.execute.return_value.fetchone.return_value = {"tested_capacity": 4}
        @contextmanager
        def fake_connection():
            yield fake_conn
        with patch.object(governance, "ensure_schema"), patch("database.connection", fake_connection):
            with self.assertRaises(governance.GovernanceError):
                governance.configure_coordinator(coordinator_id, 5, ["member-1"], ["software"])

    def test_remote_capacity_report_hmac_and_replay_protection(self):
        from contextlib import contextmanager
        from unittest.mock import MagicMock, patch
        import hashlib
        import time
        coordinator_id = "00000000-0000-0000-0000-000000000001"
        token = "gcn_test_remote_secret_value_0123456789"
        timestamp = str(int(time.time()))
        nonce = "nonce_value_0123456789"
        path = "/api/coordination/remote/" + coordinator_id + "/report"
        body = b'{"metrics":{"tested_capacity":10}}'
        signature = governance.sign_remote_report(token, "POST", path, timestamp, nonce, body)
        headers = {
            "Authorization": "Bearer " + token, "X-GreenCo-Timestamp": timestamp,
            "X-GreenCo-Nonce": nonce, "X-GreenCo-Signature": signature
        }
        conn = MagicMock()
        used_nonces = set()
        def execute(query, params=None):
            result = MagicMock()
            if "SELECT token_sha256" in query:
                result.fetchone.return_value = {"token_sha256": hashlib.sha256(token.encode()).hexdigest()}
            elif "INSERT INTO concierge_coordinator_nonces" in query:
                if nonce not in used_nonces:
                    used_nonces.add(nonce)
                    result.fetchone.return_value = {"nonce": nonce}
                else:
                    result.fetchone.return_value = None
            return result
        conn.execute.side_effect = execute
        @contextmanager
        def fake_connection():
            yield conn
        with patch.object(governance, "ensure_schema"), patch("database.connection", fake_connection):
            self.assertTrue(governance.authenticate_remote_report(
                coordinator_id, headers, "POST", path, body
            ))
            with self.assertRaises(PermissionError):
                governance.authenticate_remote_report(coordinator_id, headers, "POST", path, body)
            tampered = dict(headers)
            tampered["X-GreenCo-Signature"] = "0" * 64
            with self.assertRaises(PermissionError):
                governance.authenticate_remote_report(coordinator_id, tampered, "POST", path, body)
            stale = dict(headers)
            stale["X-GreenCo-Timestamp"] = str(int(time.time()) - 301)
            with self.assertRaises(PermissionError):
                governance.authenticate_remote_report(coordinator_id, stale, "POST", path, body)

    def test_recent_performance_degrades_coordinator_below_quality_threshold(self):
        from contextlib import contextmanager
        from unittest.mock import MagicMock, patch
        coordinator_id = "00000000-0000-0000-0000-000000000001"
        conn = MagicMock()
        stats = {"sample_count": 20, "completed": 18, "failed": 2,
                 "average_quality": 0.91, "p95_latency_ms": 900}
        def execute(query, params=None):
            result = MagicMock()
            if "SELECT COUNT(*) AS sample_count" in query:
                result.fetchone.return_value = stats
            return result
        conn.execute.side_effect = execute
        @contextmanager
        def fake_connection():
            yield conn
        with patch.object(governance, "ensure_schema"), patch("database.connection", fake_connection):
            result = governance.refresh_coordinator_health(coordinator_id)
        self.assertTrue(result["updated"])
        self.assertEqual(result["status"], "degraded")
        self.assertEqual(result["sample_count"], 20)
        self.assertAlmostEqual(result["error_rate"], 0.1)

    def test_performance_validation_rejects_bad_outcomes_and_scores(self):
        coordinator_id = "00000000-0000-0000-0000-000000000001"
        with patch.object(governance, "ensure_schema"):
            with self.assertRaises(governance.GovernanceError):
                governance.record_performance(coordinator_id, "job-1", "software", "unknown")
            with self.assertRaises(governance.GovernanceError):
                governance.record_performance(coordinator_id, "job-1", "software", "completed", quality_score=2)
            with self.assertRaises(governance.GovernanceError):
                governance.record_performance(coordinator_id, "job-1", "software", "failed", latency_ms=-1)

    def test_master_general_coordinator_can_cover_member_support_domain(self):
        from contextlib import contextmanager
        coordinator = {
            "coordinator_id": "00000000-0000-0000-0000-000000000001",
            "domain": "general", "status": "active", "tested_capacity": 5,
            "active_workloads": 0, "queued_workloads": 0, "p95_latency_ms": 100,
            "quality_score": 1.0, "max_active_workloads": 5,
            "assigned_user_ids": [], "allowed_domains": ["general"],
            "assigned_scopes": ["master_matrix"]
        }
        fake_conn = MagicMock()
        fake_conn.execute.return_value.fetchall.return_value = [coordinator]
        @contextmanager
        def fake_connection():
            yield fake_conn
        with patch.object(governance, "ensure_schema"), patch("database.connection", fake_connection):
            result = governance.route_workload("member_support", member_id="member-opaque-1")
        self.assertTrue(result["assigned"])
        self.assertEqual(result["domain"], "member_support")
        self.assertTrue(result["master_retains_authority"])

    def test_member_restriction_and_workload_ceiling_block_routing(self):
        from contextlib import contextmanager
        coordinator = {
            "coordinator_id": "00000000-0000-0000-0000-000000000002",
            "domain": "software", "status": "active", "tested_capacity": 4,
            "active_workloads": 2, "queued_workloads": 1, "p95_latency_ms": 100,
            "quality_score": 1.0, "max_active_workloads": 2,
            "assigned_user_ids": ["member-allowed"], "allowed_domains": ["software"],
            "assigned_scopes": ["code_review"]
        }
        fake_conn = MagicMock()
        fake_conn.execute.return_value.fetchall.return_value = [coordinator]
        @contextmanager
        def fake_connection():
            yield fake_conn
        with patch.object(governance, "ensure_schema"), patch("database.connection", fake_connection):
            denied_user = governance.route_workload("software", member_id="member-other")
            denied_capacity = governance.route_workload("software", member_id="member-allowed")
        self.assertFalse(denied_user["assigned"])
        self.assertFalse(denied_capacity["assigned"])

    def test_finishing_workload_records_performance_and_closes_lease_once(self):
        from contextlib import contextmanager
        from unittest.mock import MagicMock, patch
        lease_id = "00000000-0000-0000-0000-000000000002"
        coordinator_id = "00000000-0000-0000-0000-000000000001"
        conn = MagicMock()
        def execute(query, params=None):
            result = MagicMock()
            if "UPDATE concierge_coordinator_workload_leases" in query:
                result.fetchone.return_value = {
                    "coordinator_id": coordinator_id, "workload_id": "work-1",
                    "member_id": "member-opaque-1", "domain": "software"
                }
            return result
        conn.execute.side_effect = execute
        @contextmanager
        def fake_connection():
            yield conn
        with (
            patch.object(governance, "ensure_schema"),
            patch("database.connection", fake_connection),
            patch.object(governance, "refresh_coordinator_health", return_value={"updated": False}),
        ):
            result = governance.finish_workload(
                lease_id, "completed", quality_score=0.99, latency_ms=300
            )
        self.assertTrue(result["recorded"])
        self.assertEqual(result["outcome"], "completed")
        self.assertEqual(conn.execute.call_count, 2)

    def test_master_general_coordinator_is_fallback_for_specialist_scope(self):
        from contextlib import contextmanager
        from unittest.mock import MagicMock, patch
        coordinator_id = "00000000-0000-0000-0000-000000000001"
        lease_id = "00000000-0000-0000-0000-000000000002"
        row = {
            "coordinator_id": coordinator_id, "domain": "general", "status": "active",
            "tested_capacity": 10, "active_workloads": 0, "queued_workloads": 0,
            "p95_latency_ms": 100, "quality_score": 1.0, "max_active_workloads": 10,
            "assigned_user_ids": [], "allowed_domains": ["general"],
            "assigned_scopes": ["master_matrix"]
        }
        conn = MagicMock()
        def execute(query, params=None):
            result = MagicMock()
            if "SELECT n.coordinator_id" in query:
                result.fetchall.return_value = [row]
            elif "SELECT coordinator_id FROM concierge_coordinator_nodes" in query:
                result.fetchone.return_value = {"coordinator_id": coordinator_id}
            elif "SELECT COUNT(*) AS active_count" in query:
                result.fetchone.return_value = {"active_count": 0}
            elif "INSERT INTO concierge_coordinator_workload_leases" in query:
                result.fetchone.return_value = {"lease_id": lease_id}
            return result
        conn.execute.side_effect = execute
        @contextmanager
        def fake_connection():
            yield conn
        with patch.object(governance, "ensure_schema"), patch("database.connection", fake_connection):
            result = governance.route_workload(
                "software", member_id="member-opaque-1", scope="software", workload_id="work-1"
            )
        self.assertTrue(result["assigned"])
        self.assertEqual(result["coordinator_id"], coordinator_id)
        self.assertEqual(result["lease_id"], lease_id)

    def test_member_id_is_opaque_and_never_an_email_field(self):
        self.assertEqual(governance._string_list(["member-opaque-123"], "member_id", 1), ["member-opaque-123"])
        self.assertNotIn("email", governance._string_list(["member-opaque-123"], "member_id", 1)[0].lower())


if __name__ == "__main__":
    unittest.main()
