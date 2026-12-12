import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "knowledge" / "developer" / "king-james-version-ethics-and-moral-guidance.md"
SEEDER = ROOT / "scripts" / "seed_kjv_knowledge.py"


class KJVEthicsPolicyTests(unittest.TestCase):
    def test_policy_is_present_and_names_the_foundation(self):
        text = POLICY.read_text(encoding="utf-8")
        self.assertIn("King James Version", text)
        self.assertIn("foundational moral and ethical reference", text.lower())
        self.assertIn("truthfulness", text.lower())
        self.assertIn("justice", text.lower())
        self.assertIn("compassion", text.lower())
        self.assertIn("stewardship", text.lower())

    def test_policy_preserves_human_and_safety_authority(self):
        text = POLICY.read_text(encoding="utf-8").lower()
        for safeguard in (
            "not executable code",
            "founder retains final authority",
            "applicable law",
            "safety requirements",
            "consent",
            "human rights",
            "request human review",
        ):
            with self.subTest(safeguard=safeguard):
                self.assertIn(safeguard, text)

    def test_policy_requires_citable_context_and_non_coercion(self):
        text = POLICY.read_text(encoding="utf-8").lower()
        self.assertIn("book chapter:verse (kjv)", text)
        self.assertIn("surrounding passage", text)
        self.assertIn("must never be used by an agent to", text)
        self.assertIn("must not proselytize", text)

    def test_policy_is_registered_in_the_clone_volume_index(self):
        index = (ROOT / "knowledge" / "KNOWLEDGE_LIBRARY_VOLUME_INDEX.md").read_text(encoding="utf-8")
        self.assertIn("K-020", index)
        self.assertIn("king-james-version-ethics-and-moral-guidance.md", index)

    def test_existing_seed_utility_is_explicit_and_local_only(self):
        text = SEEDER.read_text(encoding="utf-8")
        self.assertIn("def load_local_corpus", text)
        self.assertIn("def seed(", text)
        self.assertIn("Set GREENCO_KJV_LICENSE_JURISDICTION=US", text)
        self.assertIn("network downloads are disabled", text)


if __name__ == "__main__":
    unittest.main()
