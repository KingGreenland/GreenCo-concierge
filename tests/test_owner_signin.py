import os
import secrets
import tempfile
import unittest
from unittest.mock import patch

from argon2 import PasswordHasher

import owner_auth


class OwnerPasswordAuthenticationTests(unittest.TestCase):
    def setUp(self):
        self.password = secrets.token_urlsafe(32)
        self.secret_file = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", delete=False)
        self.secret_file.write(PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2, hash_len=32, salt_len=16).hash(self.password) + "\n")
        self.secret_file.close()
        self.env = patch.dict(os.environ, {
            "OWNER_EMAILS": "greenlandcommunications@gmail.com",
            "OWNER_PASSWORD_FILE": self.secret_file.name,
            "OWNER_SESSION_SECRET": secrets.token_urlsafe(48),
        }, clear=False)
        self.env.start()
        os.environ.pop("OWNER_PASSWORD", None)

    def tearDown(self):
        self.env.stop()
        os.unlink(self.secret_file.name)

    def test_password_auth_does_not_require_google_cloud(self):
        for key in ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "GOOGLE_REDIRECT_URI"):
            os.environ.pop(key, None)
        self.assertTrue(owner_auth.password_login_configured())
        self.assertTrue(owner_auth.configured())

    def test_only_authorized_owner_email_and_exact_secret_file_password_are_accepted(self):
        self.assertTrue(owner_auth.verify_owner_password(
            "GREENLANDCOMMUNICATIONS@gmail.com", self.password
        ))
        self.assertFalse(owner_auth.verify_owner_password(
            "other@example.com", self.password
        ))
        self.assertFalse(owner_auth.verify_owner_password(
            "greenlandcommunications@gmail.com", "wrong-password"
        ))

    def test_environment_password_is_ignored(self):
        os.environ["OWNER_PASSWORD"] = secrets.token_urlsafe(32)
        self.assertTrue(owner_auth.verify_owner_password(
            "greenlandcommunications@gmail.com", self.password
        ))
        self.assertFalse(owner_auth.verify_owner_password(
            "greenlandcommunications@gmail.com", os.environ["OWNER_PASSWORD"]
        ))

    def test_plaintext_password_file_is_rejected(self):
        with open(self.secret_file.name, "w", encoding="utf-8") as secret_file:
            secret_file.write(self.password + "\n")
        self.assertFalse(owner_auth.password_login_configured())
        self.assertFalse(owner_auth.verify_owner_password(
            "greenlandcommunications@gmail.com", self.password
        ))

    def test_password_login_requires_independent_session_signing_secret(self):
        os.environ.pop("OWNER_SESSION_SECRET", None)
        self.assertFalse(owner_auth.password_login_configured())
        self.assertFalse(owner_auth.configured())

    def test_missing_secret_file_fails_closed(self):
        os.environ["OWNER_PASSWORD_FILE"] = self.secret_file.name + ".missing"
        os.environ["OWNER_PASSWORD"] = self.password
        self.assertFalse(owner_auth.password_login_configured())
        self.assertFalse(owner_auth.verify_owner_password(
            "greenlandcommunications@gmail.com", self.password
        ))

    def test_signed_owner_session_is_accepted_and_bound_to_owner(self):
        token = owner_auth.make_session("greenlandcommunications@gmail.com", now=1000)
        cookie = owner_auth.SESSION_COOKIE + "=" + token
        self.assertEqual(
            owner_auth.session_email(cookie, now=1001),
            "greenlandcommunications@gmail.com",
        )
        self.assertIsNone(owner_auth.session_email(cookie, now=1000 + owner_auth.SESSION_TTL_SECONDS))

    def test_password_length_outside_supported_range_is_rejected(self):
        self.assertFalse(owner_auth.verify_owner_password(
            "greenlandcommunications@gmail.com", "short"
        ))
        self.assertFalse(owner_auth.verify_owner_password(
            "greenlandcommunications@gmail.com", "x" * 257
        ))

    def test_password_rotation_invalidates_existing_session(self):
        token = owner_auth.make_session("greenlandcommunications@gmail.com", now=1000)
        cookie = owner_auth.SESSION_COOKIE + "=" + token
        with open(self.secret_file.name, "w", encoding="utf-8") as secret_file:
            secret_file.write(PasswordHasher().hash(secrets.token_urlsafe(32)) + "\n")
        self.assertIsNone(owner_auth.session_email(cookie, now=1001))


if __name__ == "__main__":
    unittest.main()
