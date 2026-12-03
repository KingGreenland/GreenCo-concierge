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


    def test_update_preferences_merges_sections_instead_of_erasing(self):
        from unittest.mock import MagicMock
        existing = {"conversation": {"tone": "warm"}}
        merged = {"conversation": {"tone": "warm"}, "personalization": {"enabled": False}}
        conn = MagicMock()
        first = MagicMock()
        first.fetchone.return_value = {"preferences": existing}
        second = MagicMock()
        second.fetchone.return_value = {"preferences": merged}
        conn.execute.side_effect = [first, second]
        with patch("member_accounts.database.connection") as connection:
            connection.return_value.__enter__.return_value = conn
            result = member_accounts.update_preferences(
                "00000000-0000-0000-0000-000000000001",
                {"personalization": {"enabled": False}},
            )
        self.assertEqual(result, merged)
        self.assertEqual(conn.execute.call_count, 2)

    def test_evolution_proposals_require_member_opt_in(self):
        with patch("member_accounts.get_member", return_value={
            "preferences": {"personalization": {"enabled": True, "evolution_suggestions_enabled": False}}
        }):
            with self.assertRaises(PermissionError):
                member_accounts.create_proposal(
                    "00000000-0000-0000-0000-000000000001",
                    {"conversation": {"tone": "warm"}},
                    True,
                )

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
