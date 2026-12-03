import unittest
import concierge_navigation


class ConciergePersonalizationTests(unittest.TestCase):
    def test_warm_tone_and_step_by_step_format_are_applied(self):
        result = concierge_navigation.resolve_command("open program studio")
        updated = concierge_navigation.personalize_result(result, {
            "conversation": {"tone": "warm", "format": "step_by_step", "detail_level": "balanced"},
            "work_style": {"initiative": "ask_first"},
        })
        self.assertTrue(updated["message"].startswith("1. Open Program Studio"))
        self.assertTrue(updated["personalization"]["applied"])
        self.assertEqual(updated["personalization"]["tone"], "warm")

    def test_bullets_format_is_applied(self):
        result = concierge_navigation.resolve_command("show product")
        updated = concierge_navigation.personalize_result(result, {
            "conversation": {"format": "bullets"}
        })
        self.assertIn("• Open Products and shopping", updated["message"])


    def test_interests_goals_and_personality_context_are_retained(self):
        result = concierge_navigation.resolve_command("open program studio")
        updated = concierge_navigation.personalize_result(result, {
            "conversation": {"tone": "direct", "humor": "light", "format": "bullets"},
            "work_style": {"planning_style": "structured", "feedback_style": "analytical"},
            "interests": {"topics": ["robotics", "science"]},
            "goals": {"active_goals": ["build a prototype"]},
        })
        context = updated["personalization"]
        self.assertEqual(context["interests"], ["robotics", "science"])
        self.assertEqual(context["active_goals"], ["build a prototype"])
        self.assertEqual(context["humor"], "light")
        self.assertEqual(context["feedback_style"], "analytical")

    def test_empty_preferences_leave_result_unchanged(self):
        result = concierge_navigation.resolve_command("show funding")
        before = result["message"]
        updated = concierge_navigation.personalize_result(result, {})
        self.assertEqual(updated["message"], before)
        self.assertNotIn("personalization", updated)


if __name__ == "__main__":
    unittest.main()
