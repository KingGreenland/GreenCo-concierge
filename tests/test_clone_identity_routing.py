"""Clone ownership routing tests: Clone agent identity and writes must not reuse Master IDs."""
import os
import unittest
from unittest.mock import patch

import greenco_ai_registry
import greenco_operational_log
import greenco_knowledge_bootstrap
import greenco_knowledge_research_worker


CLONE_SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"


class CloneIdentityRoutingTests(unittest.TestCase):
    def test_master_keeps_canonical_registry_and_log_ids(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "master-service"}):
            self.assertEqual(
                greenco_ai_registry._scope_ai_id("greenco-librarian"),
                "greenco-librarian",
            )
            self.assertEqual(
                greenco_operational_log._validate_system_id("greenco-librarian"),
                "greenco-librarian",
            )

    def test_clone_specialists_get_distinct_registry_and_log_ids(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": CLONE_SERVICE_ID}):
            self.assertEqual(
                greenco_ai_registry._scope_ai_id("greenco-librarian"),
                "greenco-librarian-clone",
            )
            self.assertEqual(
                greenco_operational_log._validate_system_id("greenco-librarian"),
                "greenco-librarian-clone",
            )

    def test_clone_ids_are_idempotent_and_clone_concierge_identity_is_preserved(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": CLONE_SERVICE_ID}):
            self.assertEqual(
                greenco_ai_registry._scope_ai_id("greenco-librarian-clone"),
                "greenco-librarian-clone",
            )
            self.assertEqual(
                greenco_operational_log._validate_system_id("greenco-librarian-clone"),
                "greenco-librarian-clone",
            )
            self.assertEqual(
                greenco_ai_registry._scope_ai_id("greenco-concierge-evolution-test"),
                "greenco-concierge-evolution-test",
            )
            self.assertEqual(
                greenco_operational_log._validate_system_id("greenco-concierge-evolution-test"),
                "greenco-concierge-evolution-test",
            )

    def test_clone_matrix_bootstrap_and_research_worker_fail_closed_without_isolation(self):
        env = {
            "RENDER_SERVICE_ID": CLONE_SERVICE_ID,
            "GREENCO_KNOWLEDGE_BOOTSTRAP": "true",
            "GREENCO_KNOWLEDGE_MAINTENANCE_ENABLED": "true",
            "GREENCO_KNOWLEDGE_RESEARCH_WORKER_ENABLED": "true",
        }
        with patch.dict(os.environ, env, clear=False):
            os.environ.pop("GREENCO_CLONE_MATRIX_ISOLATED", None)
            self.assertEqual(
                greenco_knowledge_bootstrap.run_if_enabled(),
                {"status": "blocked", "reason": "clone_matrix_isolation_not_verified"},
            )
            self.assertFalse(greenco_knowledge_bootstrap.start_maintenance_loop())
            self.assertEqual(
                greenco_knowledge_research_worker.start(),
                {"started": False, "reason": "clone_matrix_isolation_not_verified"},
            )


if __name__ == "__main__":
    unittest.main()
