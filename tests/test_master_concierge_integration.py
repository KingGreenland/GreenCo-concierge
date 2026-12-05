import os
import unittest
from unittest.mock import patch

import master_concierge


class MasterConciergeIntegrationTests(unittest.TestCase):
    def test_master_stages_real_request_and_existing_result(self):
        result = {"status": "navigate", "message": "Opening Program Studio.",
                  "actions": [{"type": "navigate", "path": "/programs"}]}
        package = master_concierge.orchestrate("Help me build an app", result)
        self.assertEqual(package["master"], "master-concierge")
        self.assertEqual(package["authority"], "master_only")
        self.assertEqual(package["status"], "staged_for_master_review")
        self.assertEqual(package["domain"], "engineering")
        self.assertEqual(len(package["coordinators"]), 4)
        self.assertEqual(package["master_package"]["concierge_result"], result)
        self.assertEqual(package["master_package"]["master_decision"],
                         "awaiting_master_reasoning_provider")
        self.assertFalse(package["capabilities"]["external_actions"])

    def test_safety_coordinator_blocks_external_authority(self):
        package = master_concierge.orchestrate(
            "Research this investment opportunity", {"status": "clarification", "message": "Need details."}
        )
        safety = package["master_package"]["coordinator_findings"]["safety"]
        self.assertFalse(safety["external_actions_authorized"])
        self.assertFalse(safety["payment_or_purchase_authorized"])
        self.assertFalse(safety["deployment_authorized"])

    def test_task_id_is_idempotent_for_same_request_and_result(self):
        result = {"status": "clarification", "message": "Please clarify."}
        first = master_concierge.orchestrate("Help me", result)
        second = master_concierge.orchestrate("Help me", result)
        self.assertEqual(first["task_id"], second["task_id"])

    def test_submitted_research_evidence_is_staged_and_source_labelled(self):
        evidence = [{"source": "user_supplied_document", "summary": "The proposal states a 12 month schedule."}]
        package = master_concierge.orchestrate("Compare this research", {"status": "ok"}, research_evidence=evidence)
        staged = package["master_package"]["coordinator_findings"]["research"]
        self.assertEqual(staged["supplied_evidence"], evidence)
        self.assertFalse(staged["external_research_performed"])
        self.assertIn("user_supplied_document", package["master_package"]["coordinator_findings"]["synthesis"]["evidence_sources"])

    def test_conflicting_structured_claims_are_flagged_for_master_review(self):
        evidence = [
            {"source": "source-a", "summary": "The delivery is 10 weeks.", "claim_key": "delivery_weeks", "claim_value": "10"},
            {"source": "source-b", "summary": "The delivery is 14 weeks.", "claim_key": "delivery_weeks", "claim_value": "14"},
        ]
        package = master_concierge.orchestrate("Compare the research", {"status": "ok"}, research_evidence=evidence)
        conflicts = package["master_package"]["coordinator_findings"]["synthesis"]["conflicts_requiring_review"]
        self.assertEqual(len(conflicts), 1)
        self.assertEqual(conflicts[0]["claim_key"], "delivery_weeks")
        self.assertEqual(conflicts[0]["resolution"], "master_review_required")

    def test_rejects_invalid_or_oversized_request(self):
        for message in ("", "  ", "x" * 1201, None):
            with self.subTest(message=message):
                with self.assertRaises(master_concierge.MasterOrchestrationError):
                    master_concierge.orchestrate(message, {"status": "ok"})

    def test_rejects_oversized_or_malformed_research_evidence(self):
        invalid = [
            "not-a-list",
            [{"summary": "x" * (master_concierge.MAX_FINDING_CHARS + 1)}],
            [{"source": "bad-shape"}],
        ]
        for evidence in invalid:
            with self.subTest(evidence=str(evidence)[:30]):
                with self.assertRaises(master_concierge.MasterOrchestrationError):
                    master_concierge.orchestrate("Research this", {"status": "ok"}, research_evidence=evidence)

    def test_coordinator_domain_boundary_is_enforced(self):
        with self.assertRaises(master_concierge.MasterOrchestrationError):
            master_concierge._stage("research", "task", "billing", {"x": 1})

    def test_store_requires_explicit_enablement_and_database_url(self):
        with patch.dict(os.environ, {"MASTER_TASK_STORE_ENABLED": "true", "DATABASE_URL": ""}, clear=True):
            self.assertFalse(master_concierge._database_store_enabled())
            package = master_concierge.orchestrate("Help me", {"status": "ok"})
            self.assertFalse(package["task_store"]["persisted"])
            self.assertFalse(package["capabilities"]["durable_queue"])

    def test_store_is_used_only_when_explicitly_enabled(self):
        with patch.dict(os.environ, {"MASTER_TASK_STORE_ENABLED": "true", "DATABASE_URL": "postgresql://test"}, clear=True), \
             patch.object(master_concierge, "_store_task", return_value={"enabled": True, "persisted": True, "store": "postgresql"}) as store:
            package = master_concierge.orchestrate("Help me", {"status": "ok"})
        self.assertTrue(package["task_store"]["persisted"])
        self.assertTrue(package["capabilities"]["durable_queue"])
        store.assert_called_once()

    def test_claim_requires_durable_store_and_valid_worker_identity(self):
        with patch.dict(os.environ, {"MASTER_TASK_STORE_ENABLED": "false", "DATABASE_URL": ""}, clear=True):
            with self.assertRaises(master_concierge.MasterOrchestrationError):
                master_concierge.claim_next_stage("intake", "worker-1")
        with self.assertRaises(master_concierge.MasterOrchestrationError):
            master_concierge.claim_next_stage("intake", "")

    def test_worker_completion_requires_structured_result(self):
        with patch.dict(os.environ, {"MASTER_TASK_STORE_ENABLED": "false", "DATABASE_URL": ""}, clear=True):
            with self.assertRaises(master_concierge.MasterOrchestrationError):
                master_concierge.complete_stage("task", "intake", "worker", "not-a-dict")


if __name__ == "__main__":
    unittest.main()
