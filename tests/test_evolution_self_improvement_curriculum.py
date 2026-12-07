import types
import unittest
from unittest.mock import patch

import greenco_ai_evolution_campaign as campaign


class EvolutionSelfImprovementCurriculumTests(unittest.TestCase):
    def test_evolution_ai_and_master_control_receive_specialist_logic_curricula(self):
        rows = [
            {
                "ai_id": "greenco-program-evolution-ai",
                "name": "Program Evolution AI",
                "role": "Evolution scheduler and self-assessment",
                "domain": "operations",
                "module_ref": "program_evolution_ai.py",
                "capabilities": ["ai_runtime_diagnostics"],
                "availability": "available",
                "current_status": {"evolution_state": "evolving"},
            },
            {
                "ai_id": "greenco-master-control",
                "name": "Master Control",
                "role": "Master-directed specialist coordination",
                "domain": "operations",
                "module_ref": "greenco_master_control.py",
                "capabilities": ["master_coordination"],
                "availability": "available",
                "current_status": {"evolution_state": "evolving"},
            },
        ]
        requests = []
        registry = types.SimpleNamespace(list_ais=lambda limit: rows)

        def submit_request(**kwargs):
            requests.append(kwargs)
            return {"status": "queued", "work_order_id": "curriculum-" + str(len(requests))}

        librarian = types.SimpleNamespace(submit_request=submit_request)
        with patch.dict("sys.modules", {
            "greenco_ai_registry": registry,
            "librarian_orchestrator": librarian,
        }), patch.object(campaign, "_next_batch_offset", return_value=0):
            result = campaign.run_campaign_cycle(limit=2)

        self.assertEqual(result["processed_this_cycle"], 2)
        # Speech curricula also mention these AIs in their objectives.
        # Select the dedicated priority-88 evolution curriculum, not the
        # separate priority-96 spoken-communication assignment.
        evolution_request = next(
            item for item in requests
            if item["priority"] == 88 and "greenco-program-evolution-ai" in item["objective"]
        )
        master_request = next(
            item for item in requests
            if item["priority"] == 88 and "greenco-master-control" in item["objective"]
        )
        evolution_subjects = evolution_request["subjects"]
        master_subjects = master_request["subjects"]
        self.assertTrue(any("self-assessment" in item for item in evolution_subjects))
        self.assertTrue(any("verification orchestration" in item for item in evolution_subjects))
        self.assertTrue(any("capability matching" in item for item in master_subjects))
        self.assertTrue(any("failure escalation" in item for item in master_subjects))
        for result_item in result["results"]:
            self.assertFalse(result_item["completion_gate"]["evolved"])
            self.assertIn("curriculum_completed", result_item["completion_gate"]["missing_evidence"])


if __name__ == "__main__":
    unittest.main()
