import os
import unittest
from unittest.mock import patch

import greenco_ai_registry


class CloneRegistryIsolationTests(unittest.TestCase):
    def test_master_bound_identities_are_rejected_from_clone_registry(self):
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": "",
            "GREENCO_CLONE_INTERNAL_MODE": "true",
            "GREENCO_CLONE_ID": "greenco-concierge-evolution-test",
        }):
            with self.assertRaisesRegex(greenco_ai_registry.AIRegistryError, "Master-bound"):
                greenco_ai_registry._scope_ai_id("greenco-master-control")
            with self.assertRaisesRegex(greenco_ai_registry.AIRegistryError, "Master-bound"):
                greenco_ai_registry._scope_ai_id("greenco-coordination-ai")

    def test_unknown_ai_identity_is_rejected_from_clone_registry(self):
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": "",
            "GREENCO_CLONE_INTERNAL_MODE": "true",
            "GREENCO_CLONE_ID": "greenco-concierge-evolution-test",
        }):
            with self.assertRaisesRegex(greenco_ai_registry.AIRegistryError, "outside the Clone"):
                greenco_ai_registry._scope_ai_id("unregistered-ai")

    def test_registry_blocks_database_access_before_clone_isolation(self):
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": "",
            "GREENCO_CLONE_INTERNAL_MODE": "true",
            "GREENCO_CLONE_ID": "greenco-concierge-evolution-test",
            "GREENCO_CLONE_MATRIX_ISOLATED": "false",
        }):
            with patch("database.connection") as connection:
                with self.assertRaisesRegex(RuntimeError, "database isolation is not verified"):
                    greenco_ai_registry.get_ai("greenco-librarian")
                with self.assertRaisesRegex(RuntimeError, "database isolation is not verified"):
                    greenco_ai_registry.ensure_schema()
                connection.assert_not_called()


if __name__ == "__main__":
    unittest.main()
