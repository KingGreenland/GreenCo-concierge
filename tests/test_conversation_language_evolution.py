"""Tests that conversation and language expansion stays a first-class evolution track."""
import types
import unittest
from unittest.mock import patch

import greenco_ai_evolution_campaign as campaign


class ConversationLanguageTrackTests(unittest.TestCase):
    def test_conversation_language_curriculum_is_queued_with_priority(self):
        rows = [{
            "ai_id": "greenco-conversation-ai",
            "name": "GreenCo Conversation AI",
            "role": "Conversation and language engine",
            "domain": "general",
            "capabilities": ["intent_classification", "session_context"],
            "availability": "available",
            "current_status": {"evolution_state": "evolving"},
        }]
        calls = []
        registry = types.SimpleNamespace(list_ais=lambda limit: rows)
        def submit_request(**kwargs):
            calls.append(kwargs)
            return {"status": "queued", "idempotency_key": kwargs["idempotency_key"]}
        librarian = types.SimpleNamespace(submit_request=submit_request)
        with patch.dict("sys.modules", {
            "greenco_ai_registry": registry,
            "librarian_orchestrator": librarian,
        }), patch.object(campaign, "_next_batch_offset", return_value=0):
            result = campaign.run_campaign_cycle(limit=1)
        track = result["conversation_language_expansion"]
        self.assertEqual(track["status"], "queued")
        # The cycle queues a dedicated language track, one per-AI speech
        # curriculum, and the bounded per-AI evolution curriculum.
        self.assertEqual(len(calls), 3)
        language = next(x for x in calls if x["priority"] == 98)
        self.assertTrue(any(x.startswith("Multilingual readiness") for x in language["subjects"]))
        self.assertTrue(any(x.startswith("Dataset governance") for x in language["subjects"]))
        self.assertFalse(language["requires_approval"])
        self.assertEqual(language["idempotency_key"], "conversation-language-expansion:v2:greenco-conversation-ai")
        speech = next(x for x in calls if x["priority"] == 96)
        self.assertTrue(speech["idempotency_key"].startswith("ai-speech-communication:v1:"))
        self.assertIn("spoken input", speech["objective"].lower())


if __name__ == "__main__":
    unittest.main()
