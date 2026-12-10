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

    def test_unimplemented_specialist_fails_honestly_without_fake_delivery(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": router.CLONE_SERVICE_ID}):
            result = router.dispatch_message(sender="greenco-concierge-evolution-test",
                recipient="greenco-video-evolution-ai", message="hello")
        self.assertEqual(result["status"], "unavailable")
        self.assertEqual(result["delivery"], "not_delivered")
        self.assertFalse(result["master_routed"])

    def test_reasoning_agent_returns_correlated_reply(self):
        fake = {"status":"reasoned","message":"Reasoning reply","execution_performed":False}
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": router.CLONE_SERVICE_ID}), \
             patch("greenco_reasoning_core.analyze", return_value=fake):
            result = router.dispatch_message(sender="greenco-concierge-evolution-test",
                recipient="greenco-reasoning-core", message="analyze this")
        self.assertEqual(result["status"], "delivered")
        self.assertEqual(result["reply"], "Reasoning reply")
        self.assertEqual(result["agent_result"], fake)
        self.assertFalse(result["master_routed"])
        self.assertFalse(result["persistent"])
        self.assertTrue(result["request_id"])


if __name__ == "__main__":
    unittest.main()
