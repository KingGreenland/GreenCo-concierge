import unittest
from unittest.mock import patch

import librarian_connection_checker as librarian


class OwnerGateActuatorTests(unittest.TestCase):
    def setUp(self):
        self.override_patch = patch(
            "librarian_connection_checker.gate_override_store.get_state",
            return_value="NORMAL_OPERATIONAL",
        )
        self.override_patch.start()
        self.owner = "founder@example.test"
        self.isolation = {"isolation_attested": True, "database_name": "clone", "database_host": "db.test"}

    def tearDown(self):
        self.override_patch.stop()

    def test_open_delegates_to_librarian_and_verifies_readback(self):
        session = {"session_id": "session-1", "status": "active",
                   "opened_by": "owner:" + self.owner, "sealed": False, "transfers": []}
        with patch("owner_auth.allowed_emails", return_value={self.owner}), \
             patch.object(librarian, "verify_clone_database_isolation", return_value=self.isolation), \
             patch.object(librarian.checker, "verify_schema"), \
             patch.object(librarian.fetch, "require_malware_scanner"), \
             patch.object(librarian.matrix, "verify_schema"), \
             patch.object(librarian.checker, "recent", return_value=[]), \
             patch.object(librarian.checker, "activate", return_value=session) as activate, \
             patch.object(librarian.checker, "status", return_value=session):
            result = librarian.owner_actuate_connection_checker(
                action="open", actor=self.owner, purpose="owner-approved internal test"
            )
        activate.assert_called_once_with("owner:" + self.owner, "owner-approved internal test")
        self.assertTrue(result["verified"])
        self.assertEqual(result["state"], "open")
        self.assertFalse(result["network_egress_enabled"])

    def test_administrative_closed_override_blocks_session_open(self):
        with patch("owner_auth.allowed_emails", return_value={self.owner}), \
             patch.object(librarian, "verify_clone_database_isolation", return_value=self.isolation), \
             patch.object(librarian.checker, "verify_schema"), \
             patch.object(librarian.gate_override_store, "get_state", return_value="CLOSED"), \
             patch.object(librarian.fetch, "require_malware_scanner") as scanner, \
             patch.object(librarian.checker, "activate") as activate:
            with self.assertRaisesRegex(
                librarian.LibrarianCheckerError,
                "librarian_gate_closed_by_owner_override",
            ):
                librarian.owner_actuate_connection_checker(
                    action="open", actor=self.owner, purpose="blocked by admin override"
                )
        scanner.assert_not_called()
        activate.assert_not_called()

    def test_non_owner_is_denied_before_any_gate_operation(self):
        with patch("owner_auth.allowed_emails", return_value={self.owner}), \
             patch.object(librarian.checker, "activate") as activate:
            with self.assertRaises(PermissionError):
                librarian.owner_actuate_connection_checker(
                    action="open", actor="agent@example.test", purpose="not authorized"
                )
        activate.assert_not_called()

    def test_open_is_blocked_when_librarian_gate_already_active(self):
        with patch("owner_auth.allowed_emails", return_value={self.owner}), \
             patch.object(librarian, "verify_clone_database_isolation", return_value=self.isolation), \
             patch.object(librarian.checker, "verify_schema"), \
             patch.object(librarian.fetch, "require_malware_scanner"), \
             patch.object(librarian.matrix, "verify_schema"), \
             patch.object(librarian.checker, "recent", return_value=[{"status": "active"}]), \
             patch.object(librarian.checker, "activate") as activate:
            with self.assertRaisesRegex(librarian.LibrarianCheckerError, "already_open"):
                librarian.owner_actuate_connection_checker(
                    action="open", actor=self.owner, purpose="test"
                )
        activate.assert_not_called()

    def test_close_seals_and_confirms_closed_session(self):
        active = {"session_id": "session-1", "status": "active", "sealed": False, "transfers": []}
        closed = {"session_id": "session-1", "status": "closed", "sealed": True, "transfers": []}
        with patch("owner_auth.allowed_emails", return_value={self.owner}), \
             patch.object(librarian, "verify_clone_database_isolation", return_value=self.isolation), \
             patch.object(librarian.checker, "verify_schema"), \
             patch.object(librarian.checker, "status", side_effect=[active, closed]) as status, \
             patch.object(librarian.checker, "request_owner_close") as close_request:
            result = librarian.owner_actuate_connection_checker(
                action="close", actor=self.owner, session_id="session-1"
            )
        close_request.assert_called_once_with("session-1", "owner:" + self.owner)
        self.assertTrue(result["verified"])
        self.assertEqual(result["state"], "closed")
        self.assertEqual(status.call_count, 2)

    def test_close_waits_for_pending_transfers_and_does_not_claim_success(self):
        active = {"session_id": "session-1", "status": "active", "sealed": False,
                  "transfers": [{"status": "transferring"}]}
        sealed = {"session_id": "session-1", "status": "active", "sealed": True,
                  "transfers": [{"status": "transferring"}]}
        with patch("owner_auth.allowed_emails", return_value={self.owner}), \
             patch.object(librarian, "verify_clone_database_isolation", return_value=self.isolation), \
             patch.object(librarian.checker, "verify_schema"), \
             patch.object(librarian.checker, "status", side_effect=[active, sealed]), \
             patch.object(librarian.checker, "request_owner_close") as close_request, \
             patch.object(librarian.checker, "close") as close:
            with self.assertRaisesRegex(librarian.LibrarianCheckerError, "pending_transfers"):
                librarian.owner_actuate_connection_checker(
                    action="close", actor=self.owner, session_id="session-1"
                )
        close_request.assert_called_once()
        close.assert_not_called()

    def test_unknown_action_is_rejected(self):
        with patch("owner_auth.allowed_emails", return_value={self.owner}):
            with self.assertRaisesRegex(librarian.LibrarianCheckerError, "unsupported_gate_action"):
                librarian.owner_actuate_connection_checker(action="bypass", actor=self.owner)


if __name__ == "__main__":
    unittest.main()
