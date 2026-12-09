"""Clone Filing System ownership and Master-denial tests."""
import os
import unittest
from unittest.mock import patch

import greenco_filing_system as filing
import greenco_knowledge_matrix as matrix


class CloneFilingSystemOwnershipTests(unittest.TestCase):
    def test_master_runtime_is_denied(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "srv-dc83l9tg1s2s738k9cfg"}):
            with self.assertRaises(filing.FilingSystemAccessError):
                filing.require_clone_owner()

    def test_unknown_runtime_is_denied(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(filing.FilingSystemAccessError):
                filing.require_clone_owner()

    def test_clone_runtime_is_owner(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": filing.CLONE_SERVICE_ID}):
            filing.require_clone_owner()

    def test_matrix_schema_access_denies_master_runtime_before_database_access(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "srv-dc83l9tg1s2s738k9cfg"}):
            with self.assertRaises(matrix.KnowledgeMatrixError):
                matrix.ensure_schema()

    def test_public_identity_is_clone_owned(self):
        self.assertEqual(filing.SYSTEM_ID, "greenco-filing-system-clone")
        self.assertEqual(filing.SYSTEM_NAME, "GreenCo Clone Filing System")


if __name__ == "__main__":
    unittest.main()
