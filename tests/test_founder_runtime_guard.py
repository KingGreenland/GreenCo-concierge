import unittest
from unittest.mock import MagicMock, patch

import founder_runtime_guard as guard


class FounderRuntimeGuardTests(unittest.TestCase):
    def test_missing_or_unavailable_control_fails_closed(self):
        conn = MagicMock()
        conn.execute.return_value.fetchone.return_value = {"relation": None}
        self.assertFalse(guard.execution_allowed(conn))
        with self.assertRaises(guard.FounderHoldError):
            guard.assert_execution_allowed(conn)

    def test_only_exact_configured_founder_identity_is_accepted(self):
        with patch.dict("os.environ", {"GREENCO_FOUNDER_EMAIL": "founder@example.com"}, clear=True):
            self.assertTrue(guard.is_founder("Founder@Example.com"))
            self.assertFalse(guard.is_founder("admin@example.com"))
            self.assertFalse(guard.is_founder(None))

    def test_non_founder_cannot_change_runtime_state(self):
        with patch.dict("os.environ", {"GREENCO_FOUNDER_EMAIL": "founder@example.com"}, clear=True):
            with self.assertRaises(guard.FounderControlError):
                guard.set_control_state("hold", "admin@example.com", "test", guard.HOLD_CONFIRMATION)

    def test_running_state_is_the_only_execution_permit(self):
        conn = MagicMock()
        conn.execute.side_effect = [
            MagicMock(fetchone=MagicMock(return_value={"relation": "greenco_founder_runtime_control"})),
            MagicMock(fetchone=MagicMock(return_value={"control_state": "running"})),
        ]
        self.assertTrue(guard.execution_allowed(conn))

    def test_hold_requires_exact_confirmation(self):
        with patch.dict("os.environ", {"GREENCO_FOUNDER_EMAIL": "founder@example.com"}, clear=True):
            with self.assertRaises(guard.FounderControlError):
                guard.set_control_state("hold", "founder@example.com", "stop", "STOP")

    def test_unconfigured_founder_identity_fails_closed(self):
        with patch.dict("os.environ", {}, clear=True):
            self.assertFalse(guard.is_founder("founder@example.com"))

    def test_resume_requires_explicit_confirmation(self):
        with patch.dict("os.environ", {"GREENCO_FOUNDER_EMAIL": "founder@example.com"}, clear=True):
            with patch.object(guard, "ensure_schema"), patch.object(guard, "state_from_connection",
                    return_value={"control_state": "hold"}), patch("database.connection"):
                with self.assertRaises(guard.FounderControlError):
                    guard.set_control_state("running", "founder@example.com", "resume", "yes")

    def test_retirement_is_not_a_delete_command(self):
        self.assertEqual(guard.RETIREMENT_CONFIRMATION,
                         "GREENCO: FOUNDER AUTHORIZED SYSTEM RETIREMENT")
        self.assertNotIn("DROP", guard.RETIREMENT_CONFIRMATION)


if __name__ == "__main__":
    unittest.main()
