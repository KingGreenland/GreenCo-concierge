import unittest
from unittest.mock import patch

import greenco_ai_self_reporting as reporting


class AISelfRegistrationTests(unittest.TestCase):
    @patch("greenco_operational_log.record_event", return_value={"recorded": True, "durable": True})
    @patch("greenco_ai_registry.report_self_status", return_value={"ai_id": "logged-worker"})
    @patch("greenco_ai_registry.get_ai", return_value={"ai_id": "logged-worker"})
    @patch("greenco_ai_registry.ensure_schema")
    def test_self_report_appends_to_its_own_operating_stream(
        self, ensure_schema, get_ai, report, record_event
    ):
        with patch.dict("os.environ", {}, clear=True):
            reporting.submit("logged-worker", operational_state="idle", current_activity="Waiting")
        record_event.assert_called_once()
        self.assertEqual(record_event.call_args.args[0], "logged-worker")
        self.assertEqual(record_event.call_args.args[1], "agent.self_reported")
        self.assertEqual(record_event.call_args.kwargs["metadata"]["operational_state"], "idle")

    @patch("greenco_operational_log.record_event", return_value={"recorded": False, "durable": False})
    @patch("greenco_ai_registry.report_self_status", return_value={"ai_id": "log-down-worker"})
    @patch("greenco_ai_registry.get_ai", return_value={"ai_id": "log-down-worker"})
    @patch("greenco_ai_registry.ensure_schema")
    def test_log_unavailable_does_not_break_agent_self_report(
        self, ensure_schema, get_ai, report, record_event
    ):
        with patch.dict("os.environ", {}, clear=True):
            result = reporting.submit("log-down-worker")
        self.assertEqual(result, {"ai_id": "log-down-worker"})
        record_event.assert_called_once()

    @patch("greenco_operational_log.record_event", return_value={"recorded": True, "durable": True})
    @patch("greenco_ai_registry.report_self_status", return_value={"ai_id": "logged-worker"})
    @patch("greenco_ai_registry.get_ai", return_value={"ai_id": "logged-worker"})
    @patch("greenco_ai_registry.ensure_schema")
    def test_self_report_appends_to_its_own_operating_stream(
        self, ensure_schema, get_ai, report, record_event
    ):
        with patch.dict("os.environ", {}, clear=True):
            reporting.submit("logged-worker", operational_state="idle", current_activity="Waiting")
        record_event.assert_called_once()
        self.assertEqual(record_event.call_args.args[0], "logged-worker")
        self.assertEqual(record_event.call_args.args[1], "agent.self_reported")
        self.assertEqual(record_event.call_args.kwargs["metadata"]["operational_state"], "idle")

    @patch("greenco_operational_log.record_event", return_value={"recorded": False, "durable": False})
    @patch("greenco_ai_registry.report_self_status", return_value={"ai_id": "log-down-worker"})
    @patch("greenco_ai_registry.get_ai", return_value={"ai_id": "log-down-worker"})
    @patch("greenco_ai_registry.ensure_schema")
    def test_log_unavailable_does_not_break_agent_self_report(
        self, ensure_schema, get_ai, report, record_event
    ):
        with patch.dict("os.environ", {}, clear=True):
            result = reporting.submit("log-down-worker")
        self.assertEqual(result, {"ai_id": "log-down-worker"})
        record_event.assert_called_once()

    @patch.object(reporting, "_REGISTRY_SCHEMA_READY", False)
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

    def test_tracked_function_reports_busy_then_idle(self):
        registration = {
            "ai_id": "tracked-worker",
            "name": "Tracked Worker",
            "role": "Example worker",
            "working_as": "Processes a bounded example task.",
            "domain": "testing",
            "module_ref": "workers/tracked.py",
            "capabilities": ["example"],
        }

        @reporting.track_activity(
            "tracked-worker",
            registration=registration,
            working_as="Processes a bounded example task.",
            location="workers/tracked.py",
        )
        def run_task(value):
            return value * 2

        with patch.object(reporting, "report_activity") as report:
            self.assertEqual(run_task(4), 8)

        self.assertEqual(report.call_count, 2)
        self.assertEqual(report.call_args_list[0].kwargs["operational_state"], "busy")
        self.assertEqual(report.call_args_list[1].kwargs["operational_state"], "idle")
        self.assertEqual(
            report.call_args_list[0].kwargs["registration"]["working_as"],
            "Processes a bounded example task.",
        )

    def test_tracked_function_reports_degraded_when_execution_fails(self):
        @reporting.track_activity(
            "failing-worker",
            registration={
                "ai_id": "failing-worker",
                "name": "Failing Worker",
                "role": "Example worker",
                "working_as": "Runs a failure-path test.",
                "domain": "testing",
                "module_ref": "workers/failing.py",
                "capabilities": [],
            },
            working_as="Runs a failure-path test.",
            location="workers/failing.py",
        )
        def run_task():
            raise RuntimeError("expected test failure")

        with patch.object(reporting, "report_activity") as report:
            with self.assertRaises(RuntimeError):
                run_task()

        self.assertEqual(report.call_count, 2)
        self.assertEqual(report.call_args_list[0].kwargs["operational_state"], "busy")
        self.assertEqual(report.call_args_list[1].kwargs["operational_state"], "degraded")


if __name__ == "__main__":
    unittest.main()
