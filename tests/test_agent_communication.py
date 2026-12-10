import unittest

from greenco_agent_communication import (
    CAPABILITIES,
    CLONE_AGENT_IDS,
    CommunicationError,
    capabilities_for,
    format_handoff,
    format_operating_note,
    format_reasoning_summary,
    validate_agent_text,
)
from greenco_ai_knowledge_draw_points import AGENT_DRAW_POINTS


class CloneAgentCommunicationTests(unittest.TestCase):
    def test_roster_matches_all_thirteen_runtime_knowledge_draw_points(self):
        self.assertEqual(CLONE_AGENT_IDS, frozenset(AGENT_DRAW_POINTS))
        self.assertEqual(len(CLONE_AGENT_IDS), 13)
        for agent_id in CLONE_AGENT_IDS:
            with self.subTest(agent_id=agent_id):
                result = capabilities_for(agent_id)
                self.assertEqual(set(result["capabilities"]), set(CAPABILITIES))
                self.assertEqual(result["default_output"], "plain_language")
                self.assertFalse(result["provider_calls"])
                self.assertFalse(result["persistence"])

    def test_master_and_unknown_agents_are_rejected(self):
        for agent_id in ("greenco-master-control", "greenco-coordination-ai", "unknown-agent"):
            with self.subTest(agent_id=agent_id):
                with self.assertRaises(CommunicationError):
                    capabilities_for(agent_id)

    def test_operating_note_is_readable_and_complete(self):
        note = format_operating_note(
            "greenco-filing-system-clone",
            outcome="Added a reviewed writing reference.",
            evidence="Source file committed; no database indexing claimed.",
            next_step="Run isolated catalog acceptance.",
        )
        for label in ("Outcome:", "Evidence:", "Next step:"):
            self.assertIn(label, note)
        self.assertNotIn(chr(96) * 3, note)

    def test_reasoning_summary_records_evidence_not_private_chain_of_thought(self):
        summary = format_reasoning_summary(
            "greenco-reasoning-core",
            conclusion="Defer the database write until identity is proven.",
            evidence=["Database identity has not been independently proven."],
            assumptions=["The database may be shared."],
            confidence="High confidence in the safety decision.",
            unresolved=["Which database resource is linked to Clone?"],
        )
        self.assertIn("Evidence", summary)
        self.assertIn("Unresolved questions", summary)
        self.assertIn("not private chain-of-thought", summary)

    def test_handoff_includes_blockers_and_next_action(self):
        handoff = format_handoff(
            "greenco-program-evolution-ai",
            task="Improve the language library",
            completed="Added the writing standard and tests.",
            blockers=["Durable Matrix adapter remains unverified."],
            required_from_next="Review the next language package.",
        )
        self.assertIn("Blockers:", handoff)
        self.assertIn("Requested next action:", handoff)

    def test_code_fences_are_rejected_from_human_notes(self):
        with self.assertRaises(CommunicationError):
            format_operating_note(
                "greenco-fix-coding-ai",
                outcome=chr(96) * 3 + "python\nprint('x')\n" + chr(96) * 3,
            )

    def test_text_validation_is_non_persistent_and_offline(self):
        result = validate_agent_text(
            "greenco-conversation-ai",
            "The test passed. One runtime acceptance item remains open.",
        )
        self.assertEqual(result["format"], "plain_text")
        self.assertFalse(result["persisted"])
        self.assertFalse(result["provider_called"])
        self.assertFalse(result["executed"])
        self.assertFalse(result["published"])
        self.assertTrue(result["human_review_required"])


if __name__ == "__main__":
    unittest.main()
