import unittest

import greenco_logic_system as logic


class CrossSectorLogicSystemTests(unittest.TestCase):
    def test_classifies_multiple_sectors_for_cross_domain_problem(self):
        result = logic.analyze(
            "Coordinate business administration, legal patent work, software systems, "
            "psychology and human factors, and engineering safety."
        )
        sectors = {item["sector"] for item in result["sectors"]}
        self.assertTrue({
            "business_operations", "legal_regulatory", "software_engineering_ai",
            "psychology_human_factors", "engineering_safety_quality",
            "administration_governance", "system_management",
        }.issubset(sectors))

    def test_includes_complete_problem_solving_lifecycle(self):
        result = logic.analyze("Plan a research and coordination workflow")
        stages = [item["stage"] for item in result["logic_stages"]]
        for stage in ("frame", "context", "map", "constrain", "hypothesize",
                      "design", "plan", "gate", "verify", "learn"):
            self.assertIn(stage, stages)

    def test_spending_and_consequential_actions_are_blocked(self):
        result = logic.analyze("Purchase a server and deploy publicly")
        gates = {item["gate"]: item["state"] for item in result["action_gates"]}
        self.assertEqual(gates["spending_or_financial_commitment"],
                         "blocked_pending_explicit_authorization")
        self.assertEqual(gates["production_or_irreversible_change"],
                         "blocked_pending_explicit_authorization")
        self.assertEqual(gates["spending_authority"], "disabled")
        self.assertEqual(gates["permission_escalation"], "prohibited")
        self.assertFalse(result["authority_granted"])
        self.assertFalse(result["execution_performed"])

    def test_evidence_provenance_is_preserved_and_unverified_is_not_verified(self):
        result = logic.analyze(
            "Research Pennsylvania patent law",
            evidence=[{"claim": "Example claim", "source": "Official source",
                       "authority_type": "statute", "jurisdiction": "US-PA",
                       "effective_date": "unknown", "verified": False}],
        )
        evidence = result["inputs"]["evidence"][0]
        self.assertEqual(evidence["jurisdiction"], "US-PA")
        self.assertFalse(evidence["verified"])
        self.assertIn("legal_regulatory", {x["sector"] for x in result["sectors"]})

    def test_psychology_guardrail_rejects_diagnostic_overreach(self):
        result = logic.analyze("Use psychology to improve team communication and motivation")
        sector = next(x for x in result["sectors"] if x["sector"] == "psychology_human_factors")
        self.assertIn("Do not diagnose", sector["guardrail"])

    def test_classifier_does_not_match_ai_inside_unrelated_words(self):
        result = logic.analyze("Maintain a quiet workspace")
        sectors = {item["sector"] for item in result["sectors"]}
        self.assertNotIn("software_engineering_ai", sectors)

    def test_unknown_domain_falls_back_to_general_logic(self):
        result = logic.analyze("Find a solution to an unusual challenge")
        self.assertEqual(result["sectors"][0]["sector"], "general_problem_solving")

    def test_invalid_input_is_bounded(self):
        self.assertEqual(logic.analyze(" ")[ "status"], "invalid")
        self.assertEqual(logic.analyze("x" * 5001)["status"], "invalid")

    def test_training_feedback_cannot_change_authority(self):
        result = logic.analyze("Improve the system")
        self.assertFalse(result["learning_policy"]["model_weight_training"])
        self.assertEqual(result["learning_policy"]["permission_changes"], "owner_approval_required")
        self.assertEqual(result["learning_policy"]["spending"], "disabled")


if __name__ == "__main__":
    unittest.main()
