import unittest
from unittest.mock import patch

import greenco_ai_self_reporting as reporting


class AISelfRegistrationTests(unittest.TestCase):
    @patch("greenco_ai_registry.report_self_status", return_value={"ai_id": "new-worker"})
    @patch("greenco_ai_registry.register_ai")
    @patch("greenco_ai_registry.get_ai", return_value=None)
    @patch("greenco_ai_registry.ensure_schema")
    def test_first_self_report_registers_before_reporting(
        self, ensure_schema, get_ai, register_ai, report
    ):
        result = reporting.submit(
            "new-worker",
            operational_state="idle",
            evolution_state="new",
            implementation_state="planned",
            current_location="workers/new_worker.py",
            current_activity="Created and waiting for its first task",
            registration={
                "name": "New Worker",
                "role": "Example worker",
                "working_as": "Runs the example task and reports the result to the coordinator.",
                "domain": "testing",
                "module_ref": "workers/new_worker.py",
                "capabilities": ["example"],
            },
        )
        ensure_schema.assert_called_once_with()
        get_ai.assert_called_once_with("new-worker")
        registered = register_ai.call_args.args[0]
        self.assertEqual(registered["ai_id"], "new-worker")
        self.assertEqual(registered["name"], "New Worker")
        self.assertEqual(registered["working_as"], "Runs the example task and reports the result to the coordinator.")
        self.assertEqual(report.call_args.args[1]["working_as"], registered["working_as"])
        report.assert_called_once()
        self.assertEqual(result["ai_id"], "new-worker")

    @patch("greenco_ai_registry.report_self_status", return_value={"ai_id": "known-worker"})
    @patch("greenco_ai_registry.register_ai")
    @patch("greenco_ai_registry.get_ai", return_value={"ai_id": "known-worker"})
    @patch("greenco_ai_registry.ensure_schema")
    def test_existing_ai_is_not_registered_twice(
        self, ensure_schema, get_ai, register_ai, report
    ):
        reporting.submit(
            "known-worker",
            current_location="workers/known.py",
            current_activity="Loaded and waiting",
        )
        register_ai.assert_not_called()
        report.assert_called_once()

    @patch("greenco_ai_registry.report_self_status", return_value={"ai_id": "active-worker"})
    @patch("greenco_ai_registry.register_ai")
    @patch("greenco_ai_registry.get_ai", return_value={"ai_id": "active-worker"})
    @patch("greenco_ai_registry.ensure_schema")
    def test_activity_updates_use_the_same_registry_contract(
        self, ensure_schema, get_ai, register_ai, report
    ):
        reporting.report_activity(
            "active-worker",
            operational_state="busy",
            current_location="workers/active.py:run_job",
            current_activity="Processing assigned job",
        )
        payload = report.call_args.args[1]
        self.assertEqual(payload["operational_state"], "busy")
        self.assertEqual(payload["current_activity"], "Processing assigned job")
        self.assertEqual(payload["current_location"], "workers/active.py:run_job")


if __name__ == "__main__":
    unittest.main()
