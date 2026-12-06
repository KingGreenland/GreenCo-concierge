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


    def test_cross_sector_logic_curriculum_is_queued_without_claiming_model_training(self):
        captured = []

        def submit_request(**kwargs):
            captured.append(kwargs)
            return {"status": "queued", "work_order_id": "logic-training"}

        with patch("librarian_orchestrator.submit_request", side_effect=submit_request):
            result = evolution.seed_concierge_logic_curriculum()

        self.assertEqual(result["status"], "queued")
        self.assertEqual(len(captured), 1)
        request = captured[0]
        self.assertIsNone(request["jurisdiction_code"])
        self.assertEqual(request["priority"], 97)
        self.assertFalse(request["requires_approval"])
        self.assertEqual(request["requested_by"], evolution.AI_ID)
        self.assertEqual(request["idempotency_key"],
                         "program-evolution:concierge-cross-sector-logic-curriculum:v1")
        self.assertGreaterEqual(len(request["subjects"]), 25)
        self.assertIn("not model-weight training", request["objective"])
        subjects = " ".join(request["subjects"]).lower()
        for topic in ("psychology", "administrative reasoning", "system administration",
                      "coordination", "business operations", "formal logic",
                      "causal reasoning", "distributed systems", "safety and quality",
                      "scientific method", "legal and regulatory"):
            self.assertIn(topic, subjects)

    def test_curriculum_registration_is_not_external_source_download(self):
        import inspect
        source = inspect.getsource(evolution.seed_concierge_administration_curriculum)
        self.assertIn("librarian_orchestrator.submit_request", source)
        self.assertNotIn("requests.get(", source)
        self.assertNotIn("urlopen(", source)


if __name__ == "__main__":
    unittest.main()
