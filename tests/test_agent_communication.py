import unittest

from greenco_agent_communication import (
    CLONE_AGENT_IDS, CLONE_SYSTEM_COMPONENT_IDS, CLONE_WRITING_CAPABLE_IDS, CAPABILITIES, CommunicationError, capabilities_for,
    format_handoff, format_operating_note, format_reasoning_summary, run_clone_language_capability_audit,
)


class CloneAgentCommunicationTests(unittest.TestCase):
    def test_all_specialist_agents_and_system_components_receive_same_writing_capabilities(self):
        self.assertEqual(len(CLONE_AGENT_IDS), 11)
        self.assertEqual(len(CLONE_SYSTEM_COMPONENT_IDS), 4)
        self.assertEqual(len(CLONE_WRITING_CAPABLE_IDS), 15)
        for agent_id in CLONE_WRITING_CAPABLE_IDS:
            result = capabilities_for(agent_id)
            self.assertEqual(set(result["capabilities"]), set(CAPABILITIES))
            self.assertEqual(result["default_output"], "plain_language")

    def test_offline_language_capability_audit_passes_for_all_fifteen_identities(self):
        result = run_clone_language_capability_audit()
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["identity_count"], 15)
        self.assertEqual(result["specialist_agent_count"], 11)
        self.assertEqual(result["system_component_count"], 4)
        self.assertEqual(result["english_read_access_count"], 15)
        self.assertEqual(result["writing_contract_count"], 15)
        self.assertEqual(result["external_provider_calls"], 0)
        self.assertEqual(result["database_queries"], 0)

    def test_master_bound_agents_are_outside_clone_scope(self):
        for agent_id in ("greenco-master-control", "greenco-coordination-ai"):
            with self.assertRaises(CommunicationError):
                capabilities_for(agent_id)

    def test_operating_note_is_readable_and_complete(self):
        note = format_operating_note(
            "greenco-librarian", outcome="Added a reviewed writing reference.",
            evidence="Source file committed; no database indexing claimed.",
            next_step="Run the isolated catalog acceptance test.",
        )
        for label in ("Outcome:", "Evidence:", "Next step:"):
            self.assertIn(label, note)
        self.assertNotIn("```", note)

    def test_reasoning_summary_records_evidence_not_private_chain_of_thought(self):
        summary = format_reasoning_summary(
            "greenco-reasoning-core",
            conclusion="The safer option is to defer the database write.",
            evidence=["Database identity has not been independently proven."],
            assumptions=["The current Clone database configuration may be shared."],
            confidence="High confidence in the safety decision; database identity unknown.",
            unresolved=["Which database resource is linked to the Clone?"],
        )
        self.assertIn("Evidence", summary)
        self.assertIn("Unresolved questions", summary)
        self.assertIn("not private chain-of-thought", summary)

    def test_code_fences_are_rejected_from_memory_notes(self):
        with self.assertRaises(CommunicationError):
            format_operating_note(
                "greenco-fix-coding-ai", outcome="```python\nprint('x')\n```",
                evidence="None", next_step="Store source in the code artifact.",
            )

    def test_handoff_names_blockers_and_next_action(self):
        handoff = format_handoff(
            "greenco-program-evolution-ai", task="Improve the language library",
            completed="Added the writing standard and test coverage.",
            blockers=["Durable Matrix adapter remains unverified."],
            required_from_next="Review and validate the next language package.",
        )
        self.assertIn("Blockers:", handoff)
        self.assertIn("Requested next action:", handoff)


if __name__ == "__main__":
    unittest.main()
