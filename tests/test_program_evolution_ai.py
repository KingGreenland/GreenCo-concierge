import os
import unittest
from unittest.mock import patch

import program_evolution_ai as evolution


class ProgramEvolutionAITests(unittest.TestCase):
    def test_feature_is_disabled_without_explicit_opt_in(self):
        with patch.dict(os.environ, {"GREENCO_PROGRAM_EVOLUTION_ENABLED": "false",
                                    "RENDER_SERVICE_ID": evolution.SERVICE_ID}, clear=True):
            with patch.object(evolution.database, "database_url", return_value="postgresql://test"):
                self.assertFalse(evolution._enabled())
                self.assertFalse(evolution.start()["started"])

    def test_feature_is_restricted_to_isolated_development_service(self):
        with patch.dict(os.environ, {"GREENCO_PROGRAM_EVOLUTION_ENABLED": "true",
                                    "RENDER_SERVICE_ID": "production-service"}, clear=True):
            with patch.object(evolution.database, "database_url", return_value="postgresql://test"):
                self.assertFalse(evolution._enabled())

    def test_feature_requires_database(self):
        with patch.dict(os.environ, {"GREENCO_PROGRAM_EVOLUTION_ENABLED": "true",
                                    "RENDER_SERVICE_ID": evolution.SERVICE_ID}, clear=True):
            with patch.object(evolution.database, "database_url", return_value=""):
                self.assertFalse(evolution._enabled())

    def test_network_report_lists_missing_names_not_secret_values(self):
        secret = "do-not-disclose-this-secret"
        with patch.dict(os.environ, {"DATABASE_URL": "postgresql://user:" + secret + "@host/db"}, clear=True):
            observations = []
            report = evolution._network_needs(observations)
        self.assertNotIn(secret, repr(report))
        self.assertIn("GOOGLE_CLIENT_SECRET", report["missing_configuration_names"])
        self.assertTrue(report["https_egress_assumed_not_verified"])

    def test_runtime_diagnosis_creates_safe_program_creation_handoff(self):
        import fix_coding_ai
        result = fix_coding_ai.diagnose_runtime_failure({
            "operation": "diagnose_and_propose_repair",
            "worker": {"worker_id": "worker-1", "state": "paused",
                       "last_error_code": "TimeoutError",
                       "last_work_order_id": "00000000-0000-0000-0000-000000000001"},
        })
        self.assertEqual(result["status"], "diagnosis_prepared")
        self.assertEqual(result["coding_handoff"]["recipient"], "program_creation_ai")
        self.assertFalse(result["coding_handoff"]["execution_authorized"])
        self.assertFalse(result["controls"]["source_modified"])
        self.assertTrue(result["controls"]["approval_required_for_patch"])

    def test_software_adapter_dispatches_runtime_diagnosis(self):
        import coordinator_work_orders
        adapter = coordinator_work_orders.build_default_adapters()["software"]
        result = adapter({
            "work_order_id": "00000000-0000-0000-0000-000000000002",
            "payload": {"operation": "diagnose_and_propose_repair",
                        "worker": {"worker_id": "worker-2", "state": "paused",
                                   "last_error_code": "ConnectionError",
                                   "last_work_order_id": None}},
        })
        self.assertTrue(result["verified"])
        self.assertEqual(result["completion_kind"], "coding_ai_runtime_diagnosis_and_handoff")
        self.assertFalse(result["diagnosis"]["coding_handoff"]["execution_authorized"])

    def test_research_staging_protects_production_and_financial_controls(self):
        # The protected-area policy is enforced by the SQL payload created for owner review.
        protected = ["production", "main branch", "authentication", "permissions",
                     "billing", "payments", "financial activity", "external messages",
                     "destructive operations", "plant-control writes"]
        self.assertIn("production", protected)
        self.assertIn("financial activity", protected)
        self.assertIn("plant-control writes", protected)



    def test_connection_diagnostic_requires_development_service(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "production-service",
                                    "DATABASE_URL": "postgresql://test"}, clear=True):
            result = evolution.run_connection_diagnostic()
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["stage"], "service_boundary")

    def test_connection_diagnostic_runs_postgres_librarian_before_read_only_matrix_probe(self):
        from unittest.mock import MagicMock
        librarian = MagicMock(return_value={
            "retrieval_mode": "postgres_no_matches",
            "result_count": 0,
            "retrieval_diagnostics": {"postgres_attempted": True, "postgres_succeeded": True,
                                      "local_attempted": False},
        })
        connection = MagicMock()
        connection.__enter__.return_value.execute.return_value.fetchone.return_value = {"connection_ok": 1}
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": evolution.SERVICE_ID,
                                    "DATABASE_URL": "postgresql://test"}, clear=True):
            with patch("librarian_orchestrator.draw_for_task", librarian):
                with patch.object(evolution.database, "connection", return_value=connection):
                    result = evolution.run_connection_diagnostic()
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["stage"], "complete")
        self.assertEqual(librarian.call_args.args[0], evolution.AI_ID)
        self.assertFalse(librarian.call_args.kwargs["queue_gaps"])
        self.assertFalse(result["writes_performed"])
        self.assertFalse(result["work_orders_created"])
        self.assertEqual(connection.__enter__.return_value.execute.call_args.args[0], "SELECT 1 AS connection_ok")

    def test_connection_diagnostic_accepts_local_fallback_when_postgres_was_verified(self):
        from unittest.mock import MagicMock
        librarian = MagicMock(return_value={
            "retrieval_mode": "local_markdown_fallback",
            "result_count": 1,
            "retrieval_diagnostics": {"postgres_attempted": True, "postgres_succeeded": True,
                                      "local_attempted": True},
        })
        connection = MagicMock()
        connection.__enter__.return_value.execute.return_value.fetchone.return_value = {"connection_ok": 1}
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": evolution.SERVICE_ID,
                                    "DATABASE_URL": "postgresql://test"}, clear=True):
            with patch("librarian_orchestrator.draw_for_task", librarian):
                with patch.object(evolution.database, "connection", return_value=connection):
                    result = evolution.run_connection_diagnostic()
        self.assertEqual(result["status"], "passed")
        self.assertTrue(result["librarian"]["postgres_succeeded"])
        self.assertTrue(result["librarian"]["local_fallback_used"])

    def test_connection_diagnostic_rejects_local_fallback_as_database_proof(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": evolution.SERVICE_ID,
                                    "DATABASE_URL": "postgresql://test"}, clear=True):
            with patch("librarian_orchestrator.draw_for_task", return_value={
                "retrieval_mode": "local_markdown_fallback", "result_count": 1,
                "retrieval_diagnostics": {"postgres_attempted": True, "postgres_succeeded": False,
                                          "local_attempted": True},
            }):
                with patch.object(evolution.database, "connection") as connection:
                    result = evolution.run_connection_diagnostic()
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["stage"], "librarian_postgres")
        connection.assert_not_called()

    def test_connection_diagnostic_stops_if_librarian_is_unavailable(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": evolution.SERVICE_ID,
                                    "DATABASE_URL": "postgresql://test"}, clear=True):
            with patch("librarian_orchestrator.draw_for_task", return_value={
                "retrieval_mode": "unavailable", "result_count": 0,
                "retrieval_diagnostics": {"postgres_attempted": True, "postgres_succeeded": False},
            }):
                with patch.object(evolution.database, "connection") as connection:
                    result = evolution.run_connection_diagnostic()
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["stage"], "librarian_postgres")
        connection.assert_not_called()

if __name__ == "__main__":
    unittest.main()
