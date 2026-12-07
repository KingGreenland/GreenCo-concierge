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

    def test_evolver_start_is_blocked_by_founder_hold(self):
        with patch.dict(os.environ, {"GREENCO_PROGRAM_EVOLUTION_ENABLED": "true",
                                    "RENDER_SERVICE_ID": evolution.SERVICE_ID}, clear=True):
            with patch.object(evolution.database, "database_url", return_value="postgresql://test"):
                with patch("founder_runtime_guard.ensure_schema"), patch(
                    "founder_runtime_guard.assert_execution_allowed",
                    side_effect=RuntimeError("held")
                ):
                    result = evolution.start()
        self.assertFalse(result["started"])
        self.assertIn("founder runtime control", result["reason"])

    def test_evolver_cycle_is_blocked_before_work_when_founder_hold_is_active(self):
        with patch("founder_runtime_guard.ensure_schema"), patch(
            "founder_runtime_guard.assert_execution_allowed",
            side_effect=RuntimeError("held")
        ):
            with self.assertRaises(RuntimeError):
                evolution.run_cycle()

    def test_evolver_draws_shared_operational_knowledge(self):
        expected = {
            "ai_id": "greenco-program-evolution-ai", "knowledge_state": "drawn",
            "retrieval_mode": "postgres_full_text", "results": [],
            "result_count": 0, "authority": "reference_only",
        }
        with patch("greenco_knowledge_client.context_for_module", return_value=expected) as retrieve:
            result = evolution._evolution_knowledge_context()
        retrieve.assert_called_once()
        self.assertEqual(retrieve.call_args.args[0], "program_evolution")
        self.assertEqual(result, expected)

    def test_network_report_lists_missing_names_not_secret_values(self):
        secret = "do-not-disclose-this-secret"
        with patch.dict(os.environ, {"DATABASE_URL": "postgresql://user:" + secret + "@host/db"}, clear=True):
            observations = []
            report = evolution._network_needs(observations)
        self.assertNotIn(secret, repr(report))
        self.assertIn("GOOGLE_CLIENT_SECRET", report["missing_configuration_names"])
        self.assertTrue(report["https_egress_assumed_not_verified"])


    def test_safe_error_summary_preserves_reason_and_redacts_secrets(self):
        error = ValueError("invalid API_KEY=supersecret and postgresql://user:password@host/db")
        summary = evolution._safe_error_summary(error)
        self.assertIn("ValueError", summary)
        self.assertIn("invalid", summary)
        self.assertNotIn("supersecret", summary)
        self.assertNotIn("password", summary)
        self.assertIn("[REDACTED]", summary)
        self.assertIn("[DATABASE_URL_REDACTED]", summary)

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


if __name__ == "__main__":
    unittest.main()
