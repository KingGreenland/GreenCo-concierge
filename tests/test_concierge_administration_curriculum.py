import unittest
from unittest.mock import patch

import program_evolution_ai as evolution


class ConciergeAdministrationCurriculumTests(unittest.TestCase):
    def test_curriculum_is_prioritized_across_jurisdictions(self):
        captured = []

        def submit_request(**kwargs):
            captured.append(kwargs)
            return {"status": "queued", "work_order_id": "synthetic-" + kwargs["jurisdiction_code"]}

        with patch("librarian_orchestrator.submit_request", side_effect=submit_request):
            result = evolution.seed_concierge_administration_curriculum()

        self.assertEqual(result["status"], "queued")
        self.assertEqual({x["jurisdiction_code"] for x in captured},
                         {"US-PA", "US", "EU", "GLOBAL"})
        self.assertEqual(len(captured), 4)
        for request in captured:
            self.assertEqual(request["priority"], 98)
            self.assertEqual(request["requested_by"], evolution.AI_ID)
            self.assertFalse(request["requires_approval"])
            self.assertIn("effective", request["objective"])
            self.assertIn("not legal advice", request["objective"])
            self.assertEqual(request["source"], "specialist_module")
            self.assertTrue(request["idempotency_key"].startswith(
                "program-evolution:concierge-administration-curriculum:v2:"))
        subjects = " ".join(subject for request in captured for subject in request["subjects"]).lower()
        for topic in ("patent", "pennsylvania", "contract", "licensing",
                      "privacy", "tax", "cybersecurity", "environmental",
                      "robotics", "securities", "import/export", "formal reasoning",
                      "root-cause", "product compliance", "records management"):
            self.assertIn(topic, subjects)

    def test_curriculum_registration_is_not_external_source_download(self):
        import inspect
        source = inspect.getsource(evolution.seed_concierge_administration_curriculum)
        self.assertIn("librarian_orchestrator.submit_request", source)
        self.assertNotIn("requests.get(", source)
        self.assertNotIn("urlopen(", source)


if __name__ == "__main__":
    unittest.main()
