import unittest
from greenco_agent_cross_training import AGENT_SKILLS, capability_profile, plan_collaboration, CrossTrainingError


class CrossTrainingTests(unittest.TestCase):
    def test_all_twelve_clone_agents_have_primary_and_support_skills(self):
        self.assertEqual(len(AGENT_SKILLS), 12)
        for ai_id in AGENT_SKILLS:
            profile = capability_profile(ai_id)
            self.assertTrue(profile["primary_capabilities"])
            self.assertTrue(profile["support_capabilities"])

    def test_primary_specialist_is_accountable_lead(self):
        result = plan_collaboration(required_capabilities=["code_diagnostics"], agent_states=[
            {"ai_id": "greenco-conversation-ai", "state": "idle"},
            {"ai_id": "greenco-fix-coding-ai", "state": "ready"}])
        self.assertEqual(result["lead_ai_id"], "greenco-fix-coding-ai")
        self.assertEqual(result["lead_role"], "accountable_specialist")

    def test_cross_trained_idle_agent_fills_in_when_specialist_busy(self):
        result = plan_collaboration(required_capabilities=["testing_support"], agent_states=[
            {"ai_id": "greenco-fix-coding-ai", "state": "busy", "active_work_order_id": "wo-1"},
            {"ai_id": "greenco-librarian", "state": "idle"}])
        self.assertEqual(result["lead_ai_id"], "greenco-librarian")
        self.assertEqual(result["lead_role"], "cross_trained_fallback_lead")

    def test_helpers_only_fill_missing_capabilities(self):
        result = plan_collaboration(required_capabilities=["code_diagnostics", "knowledge_curation"],
            agent_states=[
                {"ai_id": "greenco-fix-coding-ai", "state": "idle"},
                {"ai_id": "greenco-librarian", "state": "idle"},
                {"ai_id": "greenco-conversation-ai", "state": "idle"}])
        self.assertEqual(result["lead_ai_id"], "greenco-fix-coding-ai")
        self.assertEqual(result["helper_ai_ids"], ["greenco-librarian"])
        self.assertEqual(result["uncovered_capabilities"], [])

    def test_active_assignment_is_never_preempted(self):
        result = plan_collaboration(required_capabilities=["code_diagnostics"], agent_states=[
            {"ai_id": "greenco-fix-coding-ai", "state": "idle"},
            {"ai_id": "greenco-librarian", "state": "idle"}],
            active_assignments=[{"ai_id": "greenco-fix-coding-ai", "status": "processing"}])
        self.assertNotEqual(result["lead_ai_id"], "greenco-fix-coding-ai")
        self.assertTrue(any(x["reason"] == "active_assignment_protected" for x in result["rejected_agents"]))

    def test_master_and_unknown_agents_are_rejected(self):
        result = plan_collaboration(required_capabilities=["testing_support"],
            agent_states=[{"ai_id": "greenco-master-control", "state": "idle"}])
        self.assertEqual(result["status"], "unassigned")
        self.assertIsNone(result["lead_ai_id"])

    def test_duplicate_roster_entries_are_not_double_assigned(self):
        result = plan_collaboration(required_capabilities=["documentation"], agent_states=[
            {"ai_id": "greenco-librarian", "state": "idle"},
            {"ai_id": "greenco-librarian", "state": "idle"}])
        self.assertEqual(result["lead_ai_id"], "greenco-librarian")
        self.assertTrue(any(x["reason"] == "duplicate_agent_entry" for x in result["rejected_agents"]))

    def test_empty_capability_request_is_rejected(self):
        with self.assertRaises(CrossTrainingError):
            plan_collaboration(required_capabilities=[], agent_states=[])


if __name__ == "__main__":
    unittest.main()
