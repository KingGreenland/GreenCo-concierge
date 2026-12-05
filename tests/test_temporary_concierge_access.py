import os
import unittest
from unittest.mock import patch
import temporary_concierge_access as access

class TemporaryConciergeAccessTests(unittest.TestCase):
    def test_disabled_by_default(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(access.enabled())
            self.assertFalse(access.authorized("anything"))
    def test_requires_long_token(self):
        with patch.dict(os.environ, {"TEMP_CONCIERGE_CHAT_ENABLED":"true","TEMP_CONCIERGE_CHAT_TOKEN":"short"}, clear=True):
            self.assertFalse(access.enabled())
    def test_exact_token_only(self):
        secret = "t" * 48
        with patch.dict(os.environ, {"TEMP_CONCIERGE_CHAT_ENABLED":"true","TEMP_CONCIERGE_CHAT_TOKEN":secret}, clear=True):
            self.assertTrue(access.enabled())
            self.assertTrue(access.authorized(secret))
            self.assertFalse(access.authorized(secret + "x"))
            self.assertFalse(access.authorized(""))
    def test_disabled_even_with_valid_token(self):
        secret = "z" * 48
        with patch.dict(os.environ, {"TEMP_CONCIERGE_CHAT_ENABLED":"false","TEMP_CONCIERGE_CHAT_TOKEN":secret}, clear=True):
            self.assertFalse(access.authorized(secret))

if __name__ == "__main__":
    unittest.main()
