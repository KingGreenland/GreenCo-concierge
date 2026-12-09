import os
import unittest
from unittest.mock import patch

import greenco_program_proposal_store as proposal_store


class FakeStore:
    def __init__(self, status="blocked_approval"):
        self.status = status
        self.items = []

    def enqueue(self, item):
        self.items.append(item)
        return {"work_order_id": "00000000-0000-4000-8000-000000000001", "status": self.status}


class ProgramProposalStoreTests(unittest.TestCase):
    def valid_proposal(self):
        return {
            "proposal_id": "00000000-0000-4000-8000-000000000002",
            "status": "proposal_only",
            "files": [{
                "path": "src/example.py",
                "base_sha256": "a" * 64,
                "proposed_sha256": "b" * 64,
            }],
            "unified_diff": "--- a/src/example.py\n+++ b/src/example.py\n@@ -1 +1 @@\n-old\n+new\n",
        }

    def test_proposal_store_is_registered_in_internal_test_catalog(self):
        import internal_test_system
        component = next(
            row for row in internal_test_system.COMPONENTS
            if row["id"] == "program_proposal_store"
        )
        self.assertEqual(component["module"], "greenco_program_proposal_store.py")
        self.assertIn("static", component["safe_tests"])
        self.assertIn("synthetic", component["safe_tests"])
        self.assertEqual(component["protected_tests"], [])

    def test_closed_database_gate_blocks_without_store_call(self):
        store = FakeStore()
        with (
            patch.dict(os.environ, {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10"}),
            patch("database.database_writes_enabled", return_value=False),
        ):
            result = proposal_store.persist_proposal(self.valid_proposal(), "greenco-fix-coding-ai", store=store)
        self.assertEqual(result["reason"], "clone_database_write_gate_closed")
        self.assertFalse(result["persisted"])
        self.assertEqual(store.items, [])

    def test_non_clone_service_scope_blocks_before_store_call(self):
        store = FakeStore()
        with (
            patch.dict(os.environ, {"RENDER_SERVICE_ID": "other-service"}),
            patch("database.database_writes_enabled", return_value=True),
        ):
            result = proposal_store.persist_proposal(self.valid_proposal(), "greenco-fix-coding-ai", store=store)
        self.assertEqual(result["reason"], "exact_clone_service_scope_required")
        self.assertEqual(store.items, [])

    def test_valid_proposal_is_persisted_as_approval_blocked_work_order(self):
        store = FakeStore()
        with (
            patch.dict(os.environ, {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10"}),
            patch("database.database_writes_enabled", return_value=True),
        ):
            result = proposal_store.persist_proposal(self.valid_proposal(), "greenco-fix-coding-ai", store=store)
        self.assertEqual(result["status"], "persisted_pending_owner_approval")
        self.assertTrue(result["persisted"])
        self.assertTrue(result["owner_approval_required"])
        item = store.items[0]
        self.assertEqual(item["service_scope"], "clone")
        self.assertTrue(item["requires_approval"])
        self.assertEqual(item["payload"]["operation"], "review_program_change_proposal")
        self.assertFalse(item["payload"]["source_mutation_allowed"])
        self.assertFalse(item["payload"]["execution_allowed"])
        self.assertFalse(item["payload"]["deployment_allowed"])

    def test_unsafe_proposal_paths_are_rejected(self):
        proposal = self.valid_proposal()
        proposal["files"][0]["path"] = "../escape.py"
        with self.assertRaisesRegex(proposal_store.ProposalPersistenceError, "path is unsafe"):
            proposal_store.persist_proposal(proposal, "greenco-fix-coding-ai")

    def test_oversized_diff_is_blocked_without_persistence(self):
        store = FakeStore()
        proposal = self.valid_proposal()
        proposal["unified_diff"] = "x" * (proposal_store.MAX_DURABLE_DIFF_BYTES + 1)
        with (
            patch.dict(os.environ, {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10"}),
            patch("database.database_writes_enabled", return_value=True),
        ):
            result = proposal_store.persist_proposal(proposal, "greenco-fix-coding-ai", store=store)
        self.assertEqual(result["reason"], "proposal_exceeds_durable_queue_payload_limit")
        self.assertFalse(result["persisted"])
        self.assertEqual(store.items, [])

    def test_already_approved_or_existing_item_is_not_claimed_as_pending(self):
        store = FakeStore(status="queued")
        with (
            patch.dict(os.environ, {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10"}),
            patch("database.database_writes_enabled", return_value=True),
        ):
            result = proposal_store.persist_proposal(self.valid_proposal(), "greenco-fix-coding-ai", store=store)
        self.assertEqual(result["status"], "already_present")
        self.assertFalse(result["owner_approval_required"])


if __name__ == "__main__":
    unittest.main()
