import unittest
import uuid

import coordinator_training


class CoordinatorTrainingTests(unittest.TestCase):
    def test_assignment_is_bounded_and_synthetic(self):
        assignment = coordinator_training.build_assignment(str(uuid.uuid4()))
        self.assertEqual(assignment["worker"], "fix_coding_ai")
        self.assertFalse(assignment["constraints"]["execute_source"])
        self.assertFalse(assignment["constraints"]["write_repository_files"])
        self.assertTrue(assignment["constraints"]["synthetic_data_only"])

    def test_clone_owner_policy_passes_worker_that_detects_every_seeded_defect(self):
        assignment = coordinator_training.build_assignment(str(uuid.uuid4()))
        review = {"status": "repair_recommended", "findings": [{"code": code} for code in coordinator_training.EXPECTED_FINDINGS]}
        result = coordinator_training.review_training_result(assignment, review)
        self.assertEqual(result["status"], "passed")
        self.assertFalse(result["authority_granted"])
        self.assertIsNone(result["failure_owner"])

    def test_clone_owner_policy_flags_missing_detection_as_worker_gap(self):
        assignment = coordinator_training.build_assignment(str(uuid.uuid4()))
        review = {"status": "repair_recommended", "findings": [{"code": "DYNAMIC_EVAL"}]}
        result = coordinator_training.review_training_result(assignment, review)
        self.assertEqual(result["status"], "failed")
        self.assertIn("EMPTY_IMPLEMENTATION", result["missing_findings"])
        self.assertEqual(result["failure_owner"], "worker_capability_or_test_contract")


    def test_seed_uses_stable_idempotency_and_only_safe_software_scope(self):
        from unittest.mock import patch
        expected = {"work_order_id": "training-job", "status": "queued"}
        with patch("coordinator_work_orders.enqueue_work_order", return_value=expected) as enqueue:
            result = coordinator_training.seed_baseline_training_order()
        self.assertEqual(result, expected)
        kwargs = enqueue.call_args.kwargs
        self.assertEqual(kwargs["domain"], "software")
        self.assertFalse(kwargs["requires_approval"])
        self.assertEqual(kwargs["payload"]["exercise_id"], coordinator_training.EXERCISE_ID)
        self.assertEqual(kwargs["idempotency_key"], "greenco-training:fix-coding-ai-baseline:v1")

    def test_unknown_exercise_fails_closed(self):
        job = {"work_order_id": str(uuid.uuid4()), "payload": {"exercise_id": "unknown"}}
        with self.assertRaises(coordinator_training.TrainingError):
            coordinator_training.run_training_assignment(job)

    def test_full_training_assignment_runs_known_flaw_fixture(self):
        job = {"work_order_id": str(uuid.uuid4()), "payload": {"exercise_id": coordinator_training.EXERCISE_ID}}
        result = coordinator_training.run_training_assignment(job)
        self.assertTrue(result["verified"], result["clone_review"])
        self.assertEqual(result["clone_review"]["status"], "passed")
        self.assertNotIn("master_review", result)
        self.assertFalse(result["clone_review"]["authority_granted"])


if __name__ == "__main__":
    unittest.main()
