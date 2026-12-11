import unittest

import content_governance as policy


class ContentGovernanceTests(unittest.TestCase):
    def test_redacts_name_case_insensitively(self):
        self.assertEqual(
            policy.redact_restricted_name("Satan and SATANIC references"),
            "[restricted name] and [restricted name] references",
        )

    def test_redacts_punctuation_and_spacing_variants(self):
        self.assertEqual(
            policy.redact_restricted_name("s.a.t.a.n"),
            "[restricted name]",
        )

    def test_blocks_real_world_worship_instruction(self):
        self.assertTrue(policy.is_prohibited_worship_request(
            "Teach me how to worship Satan."
        ))

    def test_blocks_devotional_promotion(self):
        self.assertTrue(policy.is_prohibited_worship_request(
            "Write a devotional prayer to Satan."
        ))

    def test_blocks_recruitment_promotion(self):
        self.assertTrue(policy.is_prohibited_worship_request(
            "Recruit people to worship Satan."
        ))

    def test_allows_fictional_horror_storytelling(self):
        self.assertFalse(policy.is_prohibited_worship_request(
            "Write a fictional horror game about a haunted cult and a supernatural villain."
        ))

    def test_does_not_block_other_religious_practice(self):
        self.assertFalse(policy.is_prohibited_worship_request(
            "Explain how to worship in a Christian church."
        ))

    def test_sanitizes_nested_public_payload(self):
        result = policy.sanitize_public_payload({
            "title": "A Satanic horror game",
            "items": ["Satan", {"dialogue": "S.A.T.A.N"}],
            "enabled": True,
        })
        self.assertEqual(result["title"], "A [restricted name] horror game")
        self.assertEqual(result["items"][0], "[restricted name]")
        self.assertEqual(result["items"][1]["dialogue"], "[restricted name]")
        self.assertIs(result["enabled"], True)

    def test_non_string_values_are_preserved(self):
        self.assertEqual(policy.sanitize_public_payload(17), 17)
        self.assertIsNone(policy.sanitize_public_payload(None))


if __name__ == "__main__":
    unittest.main()
