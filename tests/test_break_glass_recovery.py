import os
import unittest
from unittest.mock import patch

import break_glass_recovery as recovery


class BreakGlassRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {
            "BREAK_GLASS_RECOVERY_SECRET": "test-only-secret-" + ("x" * 48)
        })
        self.env.start()

    def tearDown(self):
        self.env.stop()

    def test_issues_and_verifies_scoped_token(self):
        token = recovery.issue_token(action="diagnostics", ttl_seconds=120, now=1000)
        claims = recovery.verify_token(token, action="diagnostics", now=1050)
        self.assertEqual(claims["action"], "diagnostics")
        self.assertEqual(claims["expires_at"], 1120)

    def test_wrong_action_is_rejected(self):
        token = recovery.issue_token(action="diagnostics", now=1000)
        with self.assertRaises(recovery.RecoveryAuthError):
            recovery.verify_token(token, action="recovery_manifest", now=1001)

    def test_expired_token_is_rejected(self):
        token = recovery.issue_token(action="diagnostics", ttl_seconds=30, now=1000)
        with self.assertRaises(recovery.RecoveryAuthError):
            recovery.verify_token(token, action="diagnostics", now=1030)

    def test_tampered_token_is_rejected(self):
        token = recovery.issue_token(action="diagnostics", now=1000)
        altered = token[:-1] + ("A" if token[-1] != "A" else "B")
        with self.assertRaises(recovery.RecoveryAuthError):
            recovery.verify_token(altered, action="diagnostics", now=1001)

    def test_unknown_action_and_excessive_ttl_rejected(self):
        with self.assertRaises(recovery.RecoveryAuthError):
            recovery.issue_token(action="shell")
        with self.assertRaises(recovery.RecoveryAuthError):
            recovery.issue_token(action="diagnostics", ttl_seconds=901)

    def test_boolean_ttl_and_unhashable_action_are_rejected_cleanly(self):
        with self.assertRaises(recovery.RecoveryAuthError):
            recovery.issue_token(action="diagnostics", ttl_seconds=True)
        with self.assertRaises(recovery.RecoveryAuthError):
            recovery.verify_token("invalid", action=["diagnostics"], now=1000)

    def test_missing_or_short_secret_fails_closed(self):
        with patch.dict(os.environ, {"BREAK_GLASS_RECOVERY_SECRET": "short"}):
            with self.assertRaises(recovery.RecoveryAuthError):
                recovery.issue_token(action="diagnostics")

    def test_token_cannot_be_used_before_issued_or_after_expiry(self):
        token = recovery.issue_token(action="diagnostics", ttl_seconds=60, now=1000)
        with self.assertRaises(recovery.RecoveryAuthError):
            recovery.verify_token(token, action="diagnostics", now=999)
        with self.assertRaises(recovery.RecoveryAuthError):
            recovery.verify_token(token, action="diagnostics", now=1060)

    def test_policy_exposes_no_privileged_mutation(self):
        policy = recovery.public_policy()
        self.assertFalse(policy["deployment_actions"])
        self.assertFalse(policy["database_restore"])
        self.assertFalse(policy["shell_or_file_access"])
        self.assertFalse(policy["secret_readback"])


if __name__ == "__main__":
    unittest.main()
