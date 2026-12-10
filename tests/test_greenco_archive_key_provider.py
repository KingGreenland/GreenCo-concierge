import unittest

from greenco_archive_key_provider import (
    ArchiveKeyProviderUnavailable, get_archive_key, is_configured,
)


class ArchiveKeyProviderTests(unittest.TestCase):
    def test_provider_is_not_claimed_as_configured(self):
        self.assertFalse(is_configured())

    def test_key_creation_fails_closed_without_managed_provider(self):
        with self.assertRaisesRegex(ArchiveKeyProviderUnavailable, "not configured"):
            get_archive_key()

    def test_key_retrieval_fails_closed_without_managed_provider(self):
        with self.assertRaisesRegex(ArchiveKeyProviderUnavailable, "not configured"):
            get_archive_key("ci-key-reference")


if __name__ == "__main__":
    unittest.main()
