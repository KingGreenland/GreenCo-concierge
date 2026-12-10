import os
import unittest
from unittest.mock import patch

import greenco_clone_agent_router as router


class CloneAgentRouterTests(unittest.TestCase):
    def test_clone_identity_is_mandatory(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "master-service"}):
            with self.assertRaisesRegex(router.AgentMessageError, "identity"):
                router.dispatch_message(
                    sender="greenco-concierge-evolution-test",
                    recipient="greenco-conversation-ai", message="hello"
                )

    def test_master_and_unknown_recipients_are_rejected(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": router.CLONE_SERVICE_ID}):
            for recipient in ("greenco-master-control", "unknown-agent"):
                with self.subTest(recipient=recipient):
                    with self.assertRaises(router.AgentMessageError):
                        router.dispatch_message(
                            sender="greenco-concierge-evolution-test",
                            recipient=recipient, message="hello"
                        )

    def test_sender_is_fixed_to_clone_concierge(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": router.CLONE_SERVICE_ID}):
            with self.assertRaisesRegex(router.AgentMessageError, "sender"):
                router.dispatch_message(sender="greenco-master-control",
                    recipient="greenco-conversation-ai", message="hello")

    def test_message_and_context_are_bounded(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": router.CLONE_SERVICE_ID}):
            for message in ("", "x" * 1201):
                with self.subTest(length=len(message)):
                    with self.assertRaises(router.AgentMessageError):
                        router.dispatch_message(sender="greenco-concierge-evolution-test",
                            recipient="greenco-conversation-ai", message=message)
            with self.assertRaisesRegex(router.AgentMessageError, "8 turns"):
                router.dispatch_message(sender="greenco-concierge-evolution-test",
                    recipient="greenco-conversation-ai", message="hello",
                    conversation=[{"role":"user","content":"x"}] * 9)

    def test_conversation_blend_remains_unavailable_until_safe_adapter_exists(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": router.CLONE_SERVICE_ID}):
            for recipient in ("greenco-conversation-blend",):
                with self.subTest(recipient=recipient):
                    result = router.dispatch_message(sender="greenco-concierge-evolution-test",
                        recipient=recipient, message="hello")
                    self.assertEqual(result["status"], "unavailable")
                    self.assertEqual(result["delivery"], "not_delivered")
                    self.assertFalse(result["master_routed"])

    def test_reasoning_agent_returns_correlated_reply(self):
        fake = {"status":"reasoned","message":"Reasoning reply","execution_performed":False}
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": router.CLONE_SERVICE_ID}):
            with patch("greenco_reasoning_core.analyze", return_value=fake):
                result = router.dispatch_message(sender="greenco-concierge-evolution-test",
                    recipient="greenco-reasoning-core", message="analyze this")
        self.assertEqual(result["status"], "delivered")
        self.assertEqual(result["reply"], "Reasoning reply")
        self.assertEqual(result["agent_result"], fake)
        self.assertFalse(result["master_routed"])
        self.assertFalse(result["persistent"])
        self.assertTrue(result["request_id"])

    def test_knowledge_agents_use_only_read_only_search(self):
        fake = [{"title":"English language volume","source":"matrix"}]
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": router.CLONE_SERVICE_ID}):
            with patch("greenco_knowledge_retrieval.search", return_value=fake) as search:
                for recipient in ("greenco-knowledge-research-worker", "greenco-filing-system-clone"):
                    result = router.dispatch_message(sender="greenco-concierge-evolution-test",
                        recipient=recipient, message="English vocabulary")
                    self.assertEqual(result["status"], "delivered")
                    self.assertEqual(result["adapter_kind"], "read_only_knowledge_search")
                    self.assertFalse(result["worker_started"])
                    self.assertFalse(result["persistent"])
                self.assertEqual(search.call_count, 2)

    def test_program_creation_is_review_only(self):
        fake = {"status":"draft_for_review","execution_enabled":False,"deployment_enabled":False}
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": router.CLONE_SERVICE_ID}):
            with patch("program_creation_ai.create_program_plan", return_value=fake) as create:
                result = router.dispatch_message(sender="greenco-concierge-evolution-test",
                    recipient="greenco-program-creation-ai", message="Create a small inventory app")
        self.assertEqual(result["status"], "delivered")
        self.assertEqual(result["adapter_kind"], "review_only_program_plan")
        self.assertIn("review-only plan", result["reply"])
        create.assert_called_once()

    def test_fix_coding_is_static_review_only(self):
        fake = {"status":"static_review_passed","controls":{"execution":False,"source_modified":False}}
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": router.CLONE_SERVICE_ID}):
            with patch("fix_coding_ai.review_source", return_value=fake) as review:
                result = router.dispatch_message(sender="greenco-concierge-evolution-test",
                    recipient="greenco-fix-coding-ai", message="print('hello')")
        self.assertEqual(result["status"], "delivered")
        self.assertEqual(result["adapter_kind"], "static_source_review")
        review.assert_called_once()

    def test_creator_agent_is_review_only(self):
        fake = {"status":"draft_for_review","capability_status":{"sandbox_execution":False,"production_deployment":False}}
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": router.CLONE_SERVICE_ID}):
            with patch("creator_agent.create_creator_plan", return_value=fake) as create:
                result = router.dispatch_message(sender="greenco-concierge-evolution-test",
                    recipient="greenco-creator-agent", message="Design a simple storage box")
        self.assertEqual(result["status"], "delivered")
        self.assertEqual(result["adapter_kind"], "review_only_creator_plan")
        create.assert_called_once()

    def test_evolver_uses_read_only_connection_diagnostic(self):
        fake = {
            "status":"failed", "stage":"librarian_postgres",
            "writes_performed":False, "work_orders_created":False,
            "permissions_changed":False, "secrets_recorded":False,
        }
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": router.CLONE_SERVICE_ID}):
            with patch("program_evolution_ai.run_connection_diagnostic", return_value=fake) as diagnostic:
                result = router.dispatch_message(sender="greenco-concierge-evolution-test",
                    recipient="greenco-program-evolution-ai", message="Check the Librarian connection")
        self.assertEqual(result["status"], "delivered")
        self.assertEqual(result["adapter_kind"], "read_only_evolver_diagnostic")
        self.assertFalse(result["worker_started"])
        diagnostic.assert_called_once()

    def test_clone_control_is_advisory_and_never_dispatches(self):
        fake = {
            "status":"advisory_plan_only", "assignment_dispatch_enabled":False,
            "coordinator_assignment":{"queued":False,"execution_performed":False},
            "master_control_invoked":False,
        }
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": router.CLONE_SERVICE_ID}):
            with patch("greenco_clone_control.coordinate_chat", return_value=fake) as coordinate:
                result = router.dispatch_message(sender="greenco-concierge-evolution-test",
                    recipient="greenco-clone-control", message="Coordinate a system review")
        self.assertEqual(result["status"], "delivered")
        self.assertEqual(result["adapter_kind"], "advisory_clone_coordination")
        self.assertIn("No work order was queued", result["reply"])
        self.assertEqual(coordinate.call_args.kwargs["response"], {})

    def test_video_agent_is_plan_only(self):
        fake = {"status":"production_plan_only","production":{"rendering_enabled":False,"publishing_enabled":False}}
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": router.CLONE_SERVICE_ID}):
            with patch("video_evolution.create_video_project", return_value=fake) as create:
                result = router.dispatch_message(sender="greenco-concierge-evolution-test",
                    recipient="greenco-video-evolution-ai", message="Create a short educational video")
        self.assertEqual(result["status"], "delivered")
        self.assertEqual(result["adapter_kind"], "review_only_video_plan")
        create.assert_called_once()

    def test_integration_agent_validates_metadata_only(self):
        fake = [{"component_id":"site","version":"1","interface":"HTTP","capabilities":["read"],"evidence_ref":"test"}]
        message = '{"components":[{"component_id":"site","version":"1","interface":"HTTP","capabilities":["read"],"evidence_ref":"test"}]}'
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": router.CLONE_SERVICE_ID}):
            with patch("integration_deployment_ai.validate_component_contracts", return_value=fake) as validate:
                result = router.dispatch_message(sender="greenco-concierge-evolution-test",
                    recipient="greenco-integration-deployment-ai", message=message)
        self.assertEqual(result["status"], "delivered")
        self.assertEqual(result["adapter_kind"], "metadata_contract_validation")
        validate.assert_called_once_with(fake)

    def test_integration_agent_requires_structured_components(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": router.CLONE_SERVICE_ID}):
            with self.assertRaisesRegex(router.AgentMessageError, "components array"):
                router.dispatch_message(sender="greenco-concierge-evolution-test",
                    recipient="greenco-integration-deployment-ai", message="validate my site")


if __name__ == "__main__":
    unittest.main()
