"""Tests for bounded, idempotent registered-AI evolution scheduling."""
import types
import unittest
from unittest.mock import patch

import greenco_ai_evolution_campaign as campaign


class EvolutionCampaignTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {"ai_id": "greenco-fix-coding-ai", "name": "GreenCo Fix Coding AI",
             "role": "Bounded software diagnosis and repair review",
             "domain": "software", "capabilities": ["code_diagnostics", "static_review"],
             "module_ref": "fix_coding_ai.py", "availability": "available",
             "current_status": {"evolution_state": "new", "implementation_state": "functional"}},
            {"ai_id": "greenco-program-creation-ai", "name": "GreenCo Program Creation AI",
             "role": "Requirements planning and supervised program source generation",
             "domain": "software", "capabilities": ["requirements_analysis", "program_planning"],
             "module_ref": "program_creation_ai.py", "availability": "offline",
             "current_status": {"evolution_state": "evolving"}},
            {"ai_id": "greenco-clone-control", "name": "GreenCo Clone Control",
             "role": "Clone-scoped coordination and owner boundaries",
             "domain": "operations", "capabilities": ["clone_coordination"],
             "module_ref": "greenco_clone_control.py", "availability": "offline",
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
        speech = [x for x in self.queued if x["idempotency_key"].startswith("ai-speech-communication:v1:")]
        general = next(x for x in self.queued if x["idempotency_key"].startswith("ai-evolution-curriculum:v2:"))
        self.assertEqual(len(self.queued), 3)
        self.assertEqual(len(speech), 2)  # all eligible AIs, independent of the one-AI source-review batch
        self.assertTrue(all(x["priority"] == 96 for x in speech))
        self.assertTrue(all("spoken input" in x["objective"] and "spoken responses" in x["objective"] for x in speech))
        self.assertTrue(all(not x["requires_approval"] for x in speech))
        self.assertEqual(general["source"], "specialist_module")
        self.assertEqual(general["priority"], 88)
        self.assertFalse(general["requires_approval"])
        self.assertIn("acceptance tests", general["objective"])
        self.assertTrue(general["idempotency_key"].startswith("ai-evolution-curriculum:v2:"))

    def test_successive_cycles_advance_through_registered_ai_directory(self):
        rows = self.rows[:2]
        registry = types.SimpleNamespace(list_ais=lambda limit: rows)
        assigned = []
        def submit_request(**kwargs):
            if kwargs["idempotency_key"].startswith("ai-evolution-curriculum:v2:"):
                assigned.append(kwargs["objective"].split("registered AI ", 1)[1].split(".", 1)[0])
            return {"status": "queued"}
        librarian = types.SimpleNamespace(submit_request=submit_request)
        with patch.dict("sys.modules", {
            "greenco_ai_registry": registry,
            "librarian_orchestrator": librarian,
        }), patch.object(campaign, "_next_batch_offset", side_effect=[0, 1]):
            first = campaign.run_campaign_cycle(limit=1)
            second = campaign.run_campaign_cycle(limit=1)
        self.assertEqual(first["results"][0]["ai"]["ai_id"], "greenco-fix-coding-ai")
        self.assertEqual(second["results"][0]["ai"]["ai_id"], "greenco-program-creation-ai")
        self.assertEqual(len(assigned), 2)


    def test_speech_curriculum_covers_every_eligible_ai_even_when_batch_is_bounded(self):
        registry = types.SimpleNamespace(list_ais=lambda limit: self.rows)
        def submit_request(**kwargs):
            self.queued.append(kwargs)
            return {"status": "queued", "work_order_id": "speech-" + kwargs["idempotency_key"][-8:]}
        librarian = types.SimpleNamespace(submit_request=submit_request)
        with patch.dict("sys.modules", {
            "greenco_ai_registry": registry,
            "librarian_orchestrator": librarian,
        }), patch.object(campaign, "_next_batch_offset", return_value=0):
            result = campaign.run_campaign_cycle(limit=1)
        speech = [x for x in self.queued if x["idempotency_key"].startswith("ai-speech-communication:v1:")]
        self.assertEqual({x["ai_id"] for x in result["speech_communication_track"]}, {"greenco-fix-coding-ai", "greenco-program-creation-ai"})
        self.assertEqual(len(speech), 2)
        self.assertTrue(all(len(x["subjects"]) <= 40 for x in speech))
        self.assertTrue(all("microphone permission" in x["subjects"][0] for x in speech))
        self.assertTrue(all("verified speaker consent" in x["objective"] for x in speech))
        self.assertIn("speech_communication_track", result)
        self.assertIn("not proof of speech capability", result["speech_communication_policy"])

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
