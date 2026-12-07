"""Deterministic tests for the GreenCo-owned conversation baseline."""
import unittest
import greenco_conversation_ai as ai
import greenco_training_engine as training

class ConversationAITests(unittest.TestCase):
    def test_project_corpus_is_loaded(self):
        self.assertGreaterEqual(len(ai.PROJECT_CORPUS_EXAMPLES), 100)
        self.assertGreater(ai.MODEL.trained_examples, len(ai.SEED_EXAMPLES))

    def test_response_reports_project_corpus_training(self):
        result = ai.respond("hello GreenCo")
        self.assertGreaterEqual(result["training"]["project_corpus_examples"], 100)
        self.assertEqual(result["training"]["external_model_calls"], 0)

    def test_greeting_is_understood(self):
        result = ai.respond("Hello there")
        self.assertEqual(result["understanding"]["intent"], "greeting")
        self.assertIn("GreenCo", result["message"])

    def test_capabilities_are_honest(self):
        result = ai.respond("What can you do?")
        self.assertEqual(result["understanding"]["intent"], "capabilities")
        self.assertIn("not enabled", result["message"])

    def test_program_request_routes_to_program_workspace(self):
        result = ai.respond("Help me create a program")
        self.assertEqual(result["status"], "navigate")
        self.assertEqual(result["actions"][0]["path"], "/programs")

    def test_developer_requests_use_reasoning_and_knowledge_library(self):
        result = ai.respond("Help debug a Python API authentication failure")
        self.assertEqual(result["understanding"]["intent"], "developer_assistance")
        self.assertEqual(result["status"], "reasoned")
        self.assertTrue(result["knowledge_sources"])
        self.assertIn("Relevant GreenCo developer references", result["message"])
        self.assertEqual(result["training"]["external_model_calls"], 0)

    def test_conversation_ai_uses_its_own_librarian_draw_point(self):
        from unittest.mock import patch
        expected = {
            "ai_id": "greenco-conversation-ai", "knowledge_state": "drawn",
            "retrieval_mode": "postgres_full_text", "results": [],
            "result_count": 0, "authority": "reference_only",
        }
        with patch("greenco_knowledge_client.context_for_module", return_value=expected) as retrieve, \
             patch("greenco_reasoning_core.analyze", return_value={"status":"reasoned","message":"Plan"}), \
             patch("greenco_conversation_blend.enrich", side_effect=lambda **kwargs: kwargs["response"]), \
             patch("greenco_master_control.coordinate_chat", return_value={"status":"advisory"}):
            result = ai.respond("Explain a secure API testing approach")
        retrieve.assert_called_once()
        self.assertEqual(retrieve.call_args.args[0], "conversation")
        self.assertEqual(result["conversation_knowledge_context"], expected)

    def test_context_is_bounded_and_used(self):
        result = ai.respond("continue", [{"role":"user","content":"hello"}])
        self.assertTrue(result["context_used"])
        self.assertLessEqual(len(ai._context([{"role":"user","content":"x"*2000}])), 1)

    def test_classifier_does_not_overstate_confidence_for_unknown_vocabulary(self):
        result = ai.MODEL.classify("qzxv blorpt flarn glip")
        self.assertLess(result.confidence, ai.MIN_CONFIDENCE)

    def test_empty_and_oversize_messages_rejected(self):
        self.assertEqual(ai.respond(" ")["status"], "invalid")
        self.assertEqual(ai.respond("x"*1201)["status"], "invalid")

    def test_continuation_resumes_previous_task_with_context(self):
        history = [
            {"role": "user", "content": "Compare two ways to organize a research project"},
            {"role": "assistant", "content": "Would you like a structured comparison?"}
        ]
        result = ai.respond("continue", history)
        self.assertEqual(result["status"], "reasoned")
        self.assertEqual(result["understanding"]["intent"], "contextual_continuation")
        self.assertTrue(result["context_used"])
        self.assertIn("Continuing from your previous request", result["message"])
        self.assertEqual(result["conversation_state"]["persistent_memory"], False)

    def test_bare_yes_is_not_external_action_authorization(self):
        history = [
            {"role": "user", "content": "Can you prepare a deployment plan?"},
            {"role": "assistant", "content": "Would you like me to outline the next steps?"}
        ]
        result = ai.respond("yes", history)
        self.assertEqual(result["follow_up"], "confirmation")
        self.assertEqual(result["status"], "clarification")
        self.assertEqual(result["actions"], [])
        self.assertIn("does not authorize", result["message"])

    def test_context_reference_is_detected(self):
        state = ai._conversation_state([
            {"role": "user", "content": "Build a small inventory tracker"},
            {"role": "assistant", "content": "We can plan the data model."}
        ])
        self.assertEqual(ai._follow_up_type("what about its cost?", state), "context_reference")

    def test_correction_is_detected(self):
        state = ai._conversation_state([])
        self.assertEqual(ai._follow_up_type("Actually, I meant a mobile app.", state), "correction")

    def test_additive_blend_preserves_baseline_and_exposes_layers(self):
        history = [
            {"role": "user", "content": "I need help debugging a Python API"},
            {"role": "assistant", "content": "What error are you seeing?"}
        ]
        result = ai.respond("Help debug a Python API authentication failure", history)
        self.assertEqual(result["status"], "reasoned")
        blend = result["intelligence_blend"]
        self.assertEqual(blend["authority"]["final_response_owner"], "master_concierge")
        self.assertFalse(blend["memory_policy"]["persistent_memory"])
        self.assertEqual(blend["generation_backend"]["external_model_calls"], 0)
        self.assertIn("baseline_conversation_ai", blend["active_layers"])
        self.assertIn("symbolic_reasoning", blend["active_layers"])
        self.assertEqual(blend["fallback"], "baseline_response_preserved")

    def test_blend_is_not_required_for_baseline_response(self):
        import greenco_conversation_blend
        from unittest.mock import patch
        with patch.object(greenco_conversation_blend, "enrich", side_effect=RuntimeError("optional layer failed")):
            result = ai.respond("hello GreenCo")
        self.assertEqual(result["understanding"]["intent"], "greeting")
        self.assertIn("GreenCo", result["message"])
        self.assertEqual(result["intelligence_blend"]["status"], "degraded")
        self.assertEqual(result["intelligence_blend"]["fallback"], "baseline_response_preserved")

    def test_training_requires_approval(self):
        before = ai.MODEL.trained_examples
        result = training.train_approved_examples([{
            "intent":"greeting","text":"yo","reviewed":True,"non_sensitive":True
        }])
        self.assertFalse(result.accepted)
        self.assertEqual(ai.MODEL.trained_examples, before)

    def test_training_rejects_unreviewed_and_sensitive(self):
        self.assertEqual(training.validate_example("greeting","hello",reviewed=False,non_sensitive=True),
                         "human_review_required")
        self.assertEqual(training.validate_example("greeting","hello",reviewed=True,non_sensitive=False),
                         "sensitive_or_private_content_excluded")

    def test_approved_training_rebuilds_model(self):
        before = ai.MODEL.trained_examples
        result = training.train_approved_examples([{
            "intent":"greeting","text":"yo there","reviewed":True,"non_sensitive":True
        }], maintainer_approved=True)
        self.assertTrue(result.accepted)
        self.assertEqual(ai.MODEL.trained_examples, before+1)

if __name__ == "__main__":
    unittest.main()
