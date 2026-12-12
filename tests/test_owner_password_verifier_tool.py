import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from argon2 import PasswordHasher

from scripts import generate_owner_password_verifier as generator


class OwnerPasswordVerifierToolTests(unittest.TestCase):
    def test_generates_argon2id_verifier_without_printing_raw_password(self):
        password = "test-only-password-never-use-in-production"
        output = io.StringIO()
        with patch.object(generator, "getpass", side_effect=[password, password]), redirect_stdout(output):
            self.assertEqual(generator.main(), 0)
        verifier = output.getvalue().strip()
        self.assertTrue(verifier.startswith("$argon2id$"))
        self.assertNotIn(password, verifier)
        self.assertTrue(PasswordHasher().verify(verifier, password))

    def test_rejects_short_password_without_printing_any_value(self):
        output = io.StringIO()
        with patch.object(generator, "getpass", side_effect=["short", "short"]), redirect_stdout(output):
            with self.assertRaisesRegex(SystemExit, "at least 16"):
                generator.main()
        self.assertEqual(output.getvalue(), "")

    def test_rejects_password_longer_than_login_limit(self):
        output = io.StringIO()
        long_password = "x" * 257
        with patch.object(generator, "getpass", side_effect=[long_password, long_password]), redirect_stdout(output):
            with self.assertRaisesRegex(SystemExit, "16 to 256"):
                generator.main()
        self.assertEqual(output.getvalue(), "")

    def test_rejects_mismatched_confirmation_without_printing_any_value(self):
        output = io.StringIO()
        with patch.object(generator, "getpass", side_effect=["test-only-password-never-use", "different-test-password"]), redirect_stdout(output):
            with self.assertRaisesRegex(SystemExit, "do not match"):
                generator.main()
        self.assertEqual(output.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
