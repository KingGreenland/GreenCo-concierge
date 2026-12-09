import unittest

import greenco_ai_evolution_campaign


class AIEvolutionCampaignCapabilityTests(unittest.TestCase):
    def test_capability_subjects_are_split_to_librarian_limits(self):
        capabilities = [
            "capability_" + str(index) + "_" + ("x" * 35)
            for index in range(24)
        ]

        subjects = greenco_ai_evolution_campaign._capability_subjects(capabilities)

        self.assertTrue(subjects)
        self.assertTrue(all(len(subject) <= 240 for subject in subjects))
        flattened = ", ".join(
            subject.removeprefix("Capability practice: ") for subject in subjects
        )
        for capability in capabilities:
            self.assertIn(capability, flattened)


if __name__ == "__main__":
    unittest.main()
