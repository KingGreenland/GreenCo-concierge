import unittest

import email_validation


class EmailValidationTests(unittest.TestCase):
    def test_accepts_common_addresses_and_idna_domains(self):
        for value in (
            "person@example.com",
            "first.last+tag@example.co.uk",
            "owner@xn--bcher-kva.example",
            "owner@bücher.example",
        ):
            with self.subTest(value=value):
                self.assertTrue(email_validation.is_valid_email(value))

    def test_rejects_malformed_addresses(self):
        for value in (
            "", "plain-text", "a@@example.com", "@example.com", "a@example",
            ".a@example.com", "a.@example.com", "a..b@example.com",
            "a@-example.com", "a@example-.com", "a@example..com",
            "a@exa mple.com", "a@example.com\nBcc:other@example.com",
            "a@example.c", "a" * 65 + "@example.com",
        ):
            with self.subTest(value=value):
                self.assertFalse(email_validation.is_valid_email(value))

    def test_rejects_oversized_or_adversarial_strings_in_bounded_time(self):
        adversarial = "!" * 100_000 + "@example.com"
        self.assertFalse(email_validation.is_valid_email(adversarial))
        self.assertFalse(email_validation.is_valid_email("!" * 100_000))


if __name__ == "__main__":
    unittest.main()
