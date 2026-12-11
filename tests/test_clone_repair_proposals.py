import hashlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


class CloneRepairProposalTests(unittest.TestCase):
    def test_stages_hash_pinned_diff_without_mutating_source(self):
        import greenco_program_workbench
        from clone_repair_proposals import stage_source_repair_proposal

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "sample.py"
            target.write_text("value = 1\n", encoding="utf-8")
            original = target.read_bytes()
            expected = hashlib.sha256(original).hexdigest()
            with patch.object(greenco_program_workbench, "TRUSTED_REPOSITORY_ROOT", root):
                with patch.dict(os.environ, {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10"}):
                    result = stage_source_repair_proposal({
                        "work_order_id": "test-work-order",
                        "domain": "software",
                        "payload": {
                            "operation": "stage_source_repair_proposal",
                            "ai_id": "greenco-fix-coding-ai",
                            "changes": [{
                                "path": "sample.py",
                                "content": "value = 2\n",
                                "expected_sha256": expected,
                            }],
                        },
                    })

            self.assertTrue(result["verified"])
            self.assertEqual(result["proposal_status"], "proposal_only")
            self.assertEqual(result["patch_sha256"], hashlib.sha256(
                result["unified_diff"].encode("utf-8")
            ).hexdigest())
            self.assertFalse(result["source_written"])
            self.assertFalse(result["tests_run"])
            self.assertFalse(result["committed"])
            self.assertEqual(target.read_bytes(), original)

    def test_rejects_non_clone_runtime(self):
        from clone_repair_proposals import RepairProposalError, stage_source_repair_proposal
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "srv-dc83l9tg1s2s738k9cfg"}):
            with self.assertRaises(RepairProposalError):
                stage_source_repair_proposal({
                    "domain": "software",
                    "payload": {"operation": "stage_source_repair_proposal", "changes": []},
                })

    def test_rejects_wrong_operation(self):
        from clone_repair_proposals import RepairProposalError, stage_source_repair_proposal
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10"}):
            with self.assertRaises(RepairProposalError):
                stage_source_repair_proposal({
                    "domain": "software",
                    "payload": {"operation": "execute_arbitrary_code", "changes": []},
                })


if __name__ == "__main__":
    unittest.main()
