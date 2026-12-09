"""Clone Knowledge Matrix ownership and Master-denial tests."""
import os
import unittest
from unittest.mock import patch

import greenco_knowledge_matrix as matrix
import librarian_orchestrator


class CloneFilingSystemOwnershipTests(unittest.TestCase):
    def test_master_runtime_is_denied_before_database_access(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "srv-dc83l9tg1s2s738k9cfg"}):
            with self.assertRaises(matrix.KnowledgeMatrixError):
                matrix.ensure_schema()

    def test_non_clone_render_runtime_is_denied(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "srv-unrelated-service"}):
            with self.assertRaises(matrix.KnowledgeMatrixError):
                matrix.require_clone_owner()

    def test_local_test_runtime_is_permitted(self):
        with patch.dict(os.environ, {}, clear=True):
            matrix.require_clone_owner()

    def test_clone_runtime_is_owner(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10"}):
            matrix.require_clone_owner()

    def test_librarian_request_is_denied_from_master_before_queue_access(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "srv-dc83l9tg1s2s738k9cfg"}):
            with self.assertRaises(matrix.KnowledgeMatrixError):
                librarian_orchestrator.submit_request(
                    objective="test", subjects=["software"], requested_by="test"
                )

    def test_worker_adapter_rechecks_clone_ownership_at_execution(self):
        adapter = librarian_orchestrator.build_worker_adapter()
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "srv-dc83l9tg1s2s738k9cfg"}):
            with self.assertRaises(matrix.KnowledgeMatrixError):
                adapter({"payload": {"operation": "unsupported"}})

    def test_public_identity_points_to_authoritative_backend(self):
        self.assertEqual(matrix.VERSION, "greenco-knowledge-matrix/0.1.0")
        self.assertTrue(callable(matrix.self_report))
        self.assertTrue(callable(matrix.build_worker_adapter))


if __name__ == "__main__":
    unittest.main()
