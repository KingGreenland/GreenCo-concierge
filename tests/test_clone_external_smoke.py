import unittest

from scripts.clone_external_smoke import evaluate_gate_readiness


class CloneExternalSmokeTests(unittest.TestCase):
    def test_missing_database_attestation_and_scanner_are_reported_as_fail_closed(self):
        report = evaluate_gate_readiness(
            {"database_connected": False},
            {"configured": False, "reachable": False},
            401,
        )
        self.assertFalse(report["gate_prerequisites_passed"])
        self.assertTrue(report["blocked_fail_closed"])
        self.assertEqual(report["gate_state"], "blocked_fail_closed")
        self.assertEqual(len(report["gate_blockers"]), 2)

    def test_all_prerequisites_can_be_ready_without_activating_gate(self):
        report = evaluate_gate_readiness(
            {"database_connected": True},
            {"configured": True, "reachable": True},
            401,
        )
        self.assertTrue(report["gate_prerequisites_passed"])
        self.assertFalse(report["blocked_fail_closed"])
        self.assertEqual(report["gate_state"], "ready_but_not_activated")

    def test_missing_or_public_checker_route_is_not_a_safe_block(self):
        for status in (200, 404, 500):
            with self.subTest(status=status):
                report = evaluate_gate_readiness(
                    {"database_connected": False},
                    {"configured": False, "reachable": False},
                    status,
                )
                self.assertFalse(report["blocked_fail_closed"])
                self.assertEqual(report["gate_state"], "failed_security_or_route_check")


    def test_member_service_503_is_safe_only_for_exact_generic_error_body(self):
        from scripts.clone_external_smoke import sensitive_route_is_blocked
        self.assertTrue(sensitive_route_is_blocked(
            "/api/member/identity", 503,
            {"error": "Your identity records are temporarily unavailable"},
        ))
        self.assertTrue(sensitive_route_is_blocked(
            "/api/member/tasks", 503,
            {"error": "Task storage is temporarily unavailable"},
        ))
        self.assertFalse(sensitive_route_is_blocked(
            "/api/member/identity", 503,
            {"error": "Database failure", "identity": {"email": "private@example.invalid"}},
        ))
        self.assertFalse(sensitive_route_is_blocked(
            "/api/member/identity", 503,
            {"error": "Your identity records are temporarily unavailable", "member": "unexpected"},
        ))
        self.assertFalse(sensitive_route_is_blocked(
            "/api/member/identity", 200,
            {"identity": {"email": "private@example.invalid"}},
        ))


if __name__ == "__main__":
    unittest.main()
