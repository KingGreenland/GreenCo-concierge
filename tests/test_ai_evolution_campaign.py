"""Tests for bounded, idempotent registered-AI evolution scheduling."""
import types
import unittest
from unittest.mock import patch

import greenco_ai_evolution_campaign as campaign


class EvolutionCampaignTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {"ai_id": "ai-alpha", "name": "Alpha", "role": "Research agent",
             "domain": "research", "capabilities": ["evidence_staging"],
             "availability": "available",
             "current_status": {"evolution_state": "new", "implementation_state": "functional"}},
            {"ai_id": "ai-beta", "name": "Beta", "role": "Code agent",
             "domain": "software", "capabilities": ["code_diagnostics"],
             "availability": "offline",
             "current_status": {"evolution_state": "evolving"}},
            {"ai_id": "ai-paused", "name": "Paused", "role": "Paused agent",
             "domain": "general", "capabilities": [],
             "availability": "offline",
             "current_status": {"evolution_state": "paused"}},
        ]
        self.queued = []

    def test_queues_bounded_curriculum_for_registered_nonpaused_ais(self):
        registry = types.SimpleNamespace(list_ais=lambda limit: self.rows)
        def submit_request(**kwargs):
            self.queued.append(kwargs)
            return {"status": "queued", "idempotency_key": kwargs["idempotency_key"]}
        librarian = types.SimpleNamespace(submit_request=submit_request)
        with patch.dict("sys.modules", {
            "greenco_ai_registry": registry,
            "librarian_orchestrator": librarian,
        }), patch.object(campaign, "_next_batch_offset", return_value=0):
            result = campaign.run_campaign_cycle(limit=1)
        self.assertEqual(result["registered_ai_count"], 3)
        self.assertEqual(result["eligible_ai_count"], 2)
        self.assertEqual(result["processed_this_cycle"], 1)
        self.assertEqual(result["remaining_count"], 1)
        self.assertEqual(len(self.queued), 1)
        self.assertEqual(self.queued[0]["source"], "specialist_module")
        self.assertEqual(self.queued[0]["priority"], 88)
        self.assertFalse(self.queued[0]["requires_approval"])
        self.assertIn("acceptance tests", self.queued[0]["objective"])
        self.assertTrue(self.queued[0]["idempotency_key"].startswith("ai-evolution-curriculum:v1:"))

    def test_successive_cycles_advance_through_registered_ai_directory(self):
        rows = self.rows[:2]
        registry = types.SimpleNamespace(list_ais=lambda limit: rows)
        assigned = []
        def submit_request(**kwargs):
            assigned.append(kwargs["objective"].split("registered AI ", 1)[1].split(".", 1)[0])
            return {"status": "queued"}
        librarian = types.SimpleNamespace(submit_request=submit_request)
        with patch.dict("sys.modules", {
            "greenco_ai_registry": registry,
            "librarian_orchestrator": librarian,
        }), patch.object(campaign, "_next_batch_offset", side_effect=[0, 1]):
            first = campaign.run_campaign_cycle(limit=1)
            second = campaign.run_campaign_cycle(limit=1)
        self.assertEqual(first["results"][0]["ai"]["ai_id"], "ai-alpha")
        self.assertEqual(second["results"][0]["ai"]["ai_id"], "ai-beta")
        self.assertEqual(len(assigned), 2)

    def test_rejects_unbounded_batch_size(self):
        with self.assertRaises(ValueError):
            campaign.run_campaign_cycle(limit=26)

    def test_curriculum_queue_is_not_reported_as_completion(self):
        registry = types.SimpleNamespace(list_ais=lambda limit: self.rows[:1])
        librarian = types.SimpleNamespace(submit_request=lambda **kwargs: {"status": "queued"})
        with patch.dict("sys.modules", {
            "greenco_ai_registry": registry,
            "librarian_orchestrator": librarian,
        }), patch.object(campaign, "_next_batch_offset", return_value=0):
            result = campaign.run_campaign_cycle(limit=1)
        self.assertEqual(result["results"][0]["status"], "curriculum_queued")
        self.assertIn("not evolved or complete", result["completion_policy"])


if __name__ == "__main__":
    unittest.main()
