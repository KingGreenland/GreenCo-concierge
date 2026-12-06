import unittest
from unittest.mock import patch

import program_evolution_ai as evolution


class ConciergeAdministrationCurriculumTests(unittest.TestCase):
    def test_curriculum_is_prioritized_and_jurisdiction_tagged(self):
        captured = {}

        def submit_request(**kwargs):
            captured.update(kwargs)
            return {"status": "queued", "work_order_id": "synthetic-curriculum"}

        with patch("librarian_orchestrator.submit_request", side_effect=submit_request):
            result = evolution.seed_concierge_administration_curriculum()

        self.assertEqual(result["status"], "queued")
        self.assertEqual(captured["priority"], 98)
        self.assertEqual(captured["jurisdiction_code"], "US-PA")
        self.assertEqual(captured["requested_by"], evolution.AI_ID)
        self.assertEqual(captured["idempotency_key"],
                         "program-evolution:concierge-administration-curriculum:v1")
        self.assertFalse(captured["requires_approval"])
        subjects = " ".join(captured["subjects"]).lower()
        for topic in ("patent", "pennsylvania", "contract", "licensing",
                      "privacy", "tax", "cybersecurity", "administrative project"):
            self.assertIn(topic, subjects)
        self.assertIn("source", captured)
        self.assertIn("effective date", captured["objective"])
        self.assertIn("not legal advice", captured["objective"])

    def test_curriculum_is_not_claimed_as_external_download(self):
        # The task registration is a research-intake step, not source acquisition.
        import inspect
        source = inspect.getsource(evolution.seed_concierge_administration_curriculum)
        self.assertIn("librarian_orchestrator.submit_request", source)
        self.assertNotIn("requests.get(", source)
        self.assertNotIn("urlopen(", source)


if __name__ == "__main__":
    unittest.main()
