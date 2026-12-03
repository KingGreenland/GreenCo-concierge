import unittest
from health_evaluation import evaluate_health_intake, screen_product_suggestion

class HealthEvaluationTests(unittest.TestCase):
    def test_reviews_all_body_systems_and_preserves_reported_clues(self):
        result = evaluate_health_intake({"systems": {
            "skin_hair_nails": ["rash", "itching"],
            "gastrointestinal": ["nausea"],
            "sleep_energy": ["frequent_waking"]
        }, "context": {"onset": "three days"}})
        self.assertIn("skin_hair_nails", result["reported_clues"])
        self.assertIn("mental_health", result["body_systems_reviewed"])
        self.assertIsNone(result["diagnosis"])
        self.assertFalse(result["causality_established"])

    def test_unknown_is_not_treated_as_absent(self):
        result = evaluate_health_intake({"systems": {}})
        self.assertIn("unknown", result["missingness_note"])

    def test_urgent_clue_blocks_product_suggestions(self):
        profile = {"urgent_clues_matched": ["chest_pain"]}
        result = screen_product_suggestion({"name": "Example", "category": "wellness"}, profile)
        self.assertEqual(result["status"], "blocked_emergency")
        self.assertFalse(result["suggestion_allowed"])

    def test_incomplete_safety_context_blocks_personalization(self):
        result = screen_product_suggestion(
            {"name": "Example", "category": "wellness"}, {})
        self.assertEqual(result["status"], "insufficient_safety_context")
        self.assertFalse(result["suggestion_allowed"])

    def test_possible_allergen_blocks_product(self):
        profile = {"age_band": "adult", "allergies": ["peanut"],
                   "medications_reviewed": True, "relevant_conditions_reviewed": True,
                   "pregnancy_status_reviewed": True, "intended_use": "general",
                   "clinician_or_pharmacist_review": True}
        result = screen_product_suggestion(
            {"name": "Example", "category": "nutrition", "ingredients": ["peanut"]}, profile)
        self.assertEqual(result["status"], "blocked_possible_allergen")

    def test_even_eligible_product_requires_human_review_and_no_purchase(self):
        profile = {"age_band": "adult", "allergies": [], "medications_reviewed": True,
                   "relevant_conditions_reviewed": True, "pregnancy_status_reviewed": True,
                   "intended_use": "general", "clinician_or_pharmacist_review": True}
        result = screen_product_suggestion({"name": "Example", "category": "wellness"}, profile)
        self.assertEqual(result["status"], "eligible_for_human_review")
        self.assertFalse(result["suggestion_allowed"])
        self.assertFalse(result["purchase_enabled"])

    def test_rejects_unknown_symptom_key(self):
        with self.assertRaises(ValueError):
            evaluate_health_intake({"systems": {"skin_hair_nails": ["made_up"]}})

if __name__ == "__main__":
    unittest.main()
