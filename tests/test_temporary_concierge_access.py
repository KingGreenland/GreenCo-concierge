import os
import unittest
from unittest.mock import patch
import temporary_concierge_access as access

class TemporaryConciergeAccessTests(unittest.TestCase):
    def test_disabled_by_default(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(access.enabled())
            self.assertFalse(access.authorized())
    def test_open_when_development_flag_is_enabled(self):
        with patch.dict(os.environ, {"TEMP_CONCIERGE_CHAT_ENABLED":"true"}, clear=True):
            self.assertTrue(access.enabled())
            self.assertTrue(access.authorized())
            self.assertTrue(access.authorized("no-token-needed"))
    def test_closed_when_flag_is_false(self):
        with patch.dict(os.environ, {"TEMP_CONCIERGE_CHAT_ENABLED":"false"}, clear=True):
            self.assertFalse(access.enabled())
            self.assertFalse(access.authorized())

if __name__ == "__main__":
    unittest.main()
