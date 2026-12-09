import os
import unittest
from unittest.mock import patch

import greenco_runtime_identity as identity


class RuntimeIdentityTests(unittest.TestCase):
    def test_known_render_clone_is_clone(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": identity.RENDER_CLONE_SERVICE_ID}, clear=True):
            self.assertTrue(identity.is_clone_runtime())
            self.assertEqual(identity.service_scope(), "clone")

    def test_explicit_migrated_clone_identity_is_clone(self):
        with patch.dict(os.environ, {
            "GREENCO_CLONE_INTERNAL_MODE": "true",
            "GREENCO_CLONE_ID": identity.CLONE_CONCIERGE_ID,
            "RENDER_SERVICE_ID": "new-host-service",
        }, clear=True):
            self.assertTrue(identity.is_clone_runtime())
            self.assertEqual(identity.service_scope(), "clone")
            self.assertEqual(identity.logical_service_id(), "new-host-service")

    def test_migrated_clone_uses_explicit_logical_service_identity(self):
        with patch.dict(os.environ, {
            "GREENCO_CLONE_INTERNAL_MODE": "true",
            "GREENCO_CLONE_ID": identity.CLONE_CONCIERGE_ID,
            "GREENCO_CLONE_SERVICE_ID": "clone-node-west-01",
        }, clear=True):
            self.assertTrue(identity.is_clone_runtime())
            self.assertEqual(identity.logical_service_id(), "clone-node-west-01")

    def test_master_service_id_overrides_clone_flags(self):
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": identity.RENDER_MASTER_SERVICE_ID,
            "GREENCO_CLONE_INTERNAL_MODE": "true",
            "GREENCO_CLONE_ID": identity.CLONE_CONCIERGE_ID,
        }, clear=True):
            self.assertFalse(identity.is_clone_runtime())
            self.assertEqual(identity.service_scope(), "master")

    def test_unmarked_host_is_not_clone(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(identity.is_clone_runtime())
            self.assertEqual(identity.service_scope(), "local")


if __name__ == "__main__":
    unittest.main()
