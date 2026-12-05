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

    def test_performance_validation_rejects_bad_outcomes_and_scores(self):
        coordinator_id = "00000000-0000-0000-0000-000000000001"
        with patch.object(governance, "ensure_schema"):
            with self.assertRaises(governance.GovernanceError):
                governance.record_performance(coordinator_id, "job-1", "software", "unknown")
            with self.assertRaises(governance.GovernanceError):
                governance.record_performance(coordinator_id, "job-1", "software", "completed", quality_score=2)
            with self.assertRaises(governance.GovernanceError):
                governance.record_performance(coordinator_id, "job-1", "software", "failed", latency_ms=-1)

    def test_member_id_is_opaque_and_never_an_email_field(self):
        self.assertEqual(governance._string_list(["member-opaque-123"], "member_id", 1), ["member-opaque-123"])
        self.assertNotIn("email", governance._string_list(["member-opaque-123"], "member_id", 1)[0].lower())


if __name__ == "__main__":
    unittest.main()
