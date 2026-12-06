import os
import unittest
from unittest.mock import patch

import owner_auth


class OwnerAuthFreshnessTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {
            "OWNER_EMAILS": "founder@example.com",
            "GOOGLE_CLIENT_ID": "test-client",
            "GOOGLE_CLIENT_SECRET": "test-secret",
            "GOOGLE_REDIRECT_URI": "https://example.com/callback",
            "OWNER_SESSION_SECRET": "x" * 40,
        }, clear=True)
        self.env.start()

    def tearDown(self):
        self.env.stop()

    def test_new_session_records_issue_time_and_is_fresh(self):
        cookie = owner_auth.SESSION_COOKIE + "=" + owner_auth.make_session(
            "founder@example.com", now=1000
        )
        self.assertEqual(owner_auth.session_issued_at(cookie, now=1100), 1000)
        self.assertTrue(owner_auth.session_is_fresh(cookie, max_age_seconds=600, now=1100))

    def test_old_session_is_not_fresh_but_remains_valid_until_expiry(self):
        cookie = owner_auth.SESSION_COOKIE + "=" + owner_auth.make_session(
            "founder@example.com", now=1000
        )
        self.assertEqual(owner_auth.session_email(cookie, now=2000), "founder@example.com")
        self.assertFalse(owner_auth.session_is_fresh(cookie, max_age_seconds=600, now=2000))

    def test_legacy_session_without_issue_time_cannot_authorize_step_up(self):
        import base64
        import json
        payload = {"email": "founder@example.com", "exp": 5000}
        encoded = owner_auth._b64(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
        token = encoded + "." + owner_auth._sign(encoded)
        cookie = owner_auth.SESSION_COOKIE + "=" + token
        self.assertIsNone(owner_auth.session_issued_at(cookie, now=1000))
        self.assertFalse(owner_auth.session_is_fresh(cookie, now=1000))


if __name__ == "__main__":
    unittest.main()
