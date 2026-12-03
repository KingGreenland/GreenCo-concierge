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
        result = concierge_navigation.resolve_command("show products")
        updated = concierge_navigation.personalize_result(result, {
            "conversation": {"format": "bullets"}
        })
        self.assertIn("• Open Products and shopping", updated["message"])

    def test_empty_preferences_leave_result_unchanged(self):
        result = concierge_navigation.resolve_command("show funding")
        before = result["message"]
        updated = concierge_navigation.personalize_result(result, {})
        self.assertEqual(updated["message"], before)
        self.assertNotIn("personalization", updated)


if __name__ == "__main__":
    unittest.main()
