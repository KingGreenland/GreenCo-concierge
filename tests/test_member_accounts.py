import os
import unittest
from unittest.mock import patch

import member_accounts


class MemberAccountUnitTests(unittest.TestCase):
    def test_password_length_policy(self):
        with self.assertRaises(ValueError):
            member_accounts._hash_password("short")

    def test_session_token_is_opaque_and_hashed(self):
        token = "a" * 60
        self.assertNotEqual(member_accounts._session_hash(token), token)
        self.assertEqual(len(member_accounts._session_hash(token)), 64)

    def test_email_normalization(self):
        self.assertEqual(member_accounts._email(" User@Example.com "), "user@example.com")
        with self.assertRaises(ValueError):
            member_accounts._email("not-an-email")

    def test_encryption_key_required(self):
        with patch.dict(os.environ, {"MEMBER_DATA_ENCRYPTION_KEY": ""}):
            with self.assertRaises(RuntimeError):
                member_accounts._fernet()


    def test_fernet_encryption_round_trip(self):
        from cryptography.fernet import Fernet
        key = Fernet.generate_key().decode()
        with patch.dict(os.environ, {"MEMBER_DATA_ENCRYPTION_KEY": key}):
            cipher = member_accounts._fernet()
            encrypted = cipher.encrypt(b"private emergency profile")
            self.assertNotEqual(encrypted, b"private emergency profile")
            self.assertEqual(cipher.decrypt(encrypted), b"private emergency profile")

    def test_password_hash_and_verify(self):
        try:
            encoded = member_accounts._hash_password("correct horse battery staple")
        except ImportError:
            self.skipTest("Argon2 dependency is installed in deployment requirements")
        self.assertTrue(member_accounts._verify_password(encoded, "correct horse battery staple"))
        self.assertFalse(member_accounts._verify_password(encoded, "incorrect password"))


if __name__ == "__main__":
    unittest.main()
