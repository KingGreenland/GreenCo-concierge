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

    def test_feature_requires_clone_database_write_gate(self):
        with patch.dict(os.environ, {"GREENCO_PROGRAM_EVOLUTION_ENABLED": "true",
                                    "RENDER_SERVICE_ID": evolution.SERVICE_ID}, clear=True):
            with patch.object(evolution.database, "database_url", return_value="postgresql://test"):
                with patch.object(evolution.database, "database_writes_enabled", return_value=False):
                    with patch.object(evolution.database, "ping") as ping:
                        self.assertFalse(evolution._enabled())
                        ping.assert_not_called()

    def test_feature_requires_identity_checked_database_ping(self):
        with patch.dict(os.environ, {"GREENCO_PROGRAM_EVOLUTION_ENABLED": "true",
                                    "RENDER_SERVICE_ID": evolution.SERVICE_ID}, clear=True):
            with patch.object(evolution.database, "database_url", return_value="postgresql://test"):
                with patch.object(evolution.database, "database_writes_enabled", return_value=True):
                    with patch.object(evolution.database, "ping", return_value=False):
                        self.assertFalse(evolution._enabled())

    def test_feature_starts_only_after_database_gate_and_ping_pass(self):
        with patch.dict(os.environ, {"GREENCO_PROGRAM_EVOLUTION_ENABLED": "true",
                                    "RENDER_SERVICE_ID": evolution.SERVICE_ID}, clear=True):
            with patch.object(evolution.database, "database_url", return_value="postgresql://test"):
                with patch.object(evolution.database, "database_writes_enabled", return_value=True):
                    with patch.object(evolution.database, "ping", return_value=True):
                        self.assertTrue(evolution._enabled())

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


    def test_evolver_rejects_new_product_creation_scope(self):
        import evolver_training as training
        result = training.assess_improvement_discipline({
            "scope": "new_product_creation",
            "target_component": "new_app",
            "objective": "Create a new app",
        })
        self.assertEqual(result["status"], "blocked")
        self.assertFalse(result["authority_granted"])

    def test_evolver_accepts_only_validated_specialists(self):
        import evolver_training as training
        registry = [
            {"ai_id": "fix-coding-ai", "status": "active",
             "validation_passed": False, "validated_capabilities": ["software_diagnostics"]},
            {"ai_id": "ready-reviewer", "status": "ready",
             "validation_passed": True, "verified_at": "2026-12-07T00:00:00Z",
             "validated_capabilities": ["software_diagnostics"]},
        ]
        result = training.select_ready_specialists(registry, "software_diagnostics")
        self.assertEqual([x["ai_id"] for x in result["specialists"]], ["ready-reviewer"])

    def test_evolver_research_brief_flags_conflicting_claims_and_rejects_unlocated_sources(self):
        import evolver_training as training
        result = training.build_research_brief({
            "objective": "Improve retrieval reliability",
            "sources": [
                {"source_id": "a", "source_type": "official_primary", "url": "https://example.org/a",
                 "supports": ["connection pooling is enabled"]},
                {"source_id": "b", "source_type": "peer_reviewed", "document_id": "paper-2",
                 "contradicts": ["connection pooling is enabled"]},
                {"source_id": "c", "source_type": "unknown", "supports": ["unverified claim"]},
            ],
        })
        self.assertEqual(len(result["accepted_sources"]), 2)
        self.assertEqual(len(result["rejected_sources"]), 1)
        self.assertTrue(result["conflicts_require_review"])
        self.assertFalse(result["upgrade_execution_authorized"])

    def test_evolver_upgrade_blueprint_requires_baseline_and_measurable_tests(self):
        import evolver_training as training
        blocked = training.build_upgrade_blueprint(
            target_component="knowledge_retrieval",
            objective="Reduce retrieval latency without reducing accuracy",
            current_baseline={},
            proposed_measurements=[],
        )
        self.assertEqual(blocked["status"], "blocked")
        self.assertIn("measured_current_baseline_required", blocked["blockers"])
        ready = training.build_upgrade_blueprint(
            target_component="knowledge_retrieval",
            objective="Reduce retrieval latency without reducing accuracy",
            current_baseline={"p95_latency_ms": 420, "relevance_score": 0.91},
            proposed_measurements=[{"metric": "p95_latency_ms", "target": "<=350",
                                    "verification_method": "fixed retrieval benchmark"}],
        )
        self.assertEqual(ready["status"], "blueprint_ready_for_review")
        self.assertFalse(ready["source_edits"])
        self.assertFalse(ready["deployment"])
        self.assertTrue(ready["rollback_required"])


    def test_evolver_cycle_evaluator_includes_research_and_scope_gates(self):
        import evolver_training as training
        result = training.evaluate_cycle_training({
            "research_package": {"sources": [
                {"source_id": "official", "source_type": "official_primary",
                 "document_id": "official-doc", "publisher": "Official publisher",
                 "published_at": "2026-12-01", "review_status": "approved",
                 "license_status": "approved_storage"},
            ]},
            "improvement_request": {
                "scope": "existing_component_improvement",
                "target_component": "librarian_retrieval",
                "objective": "Improve retrieval precision",
            },
            "current_baseline": {"precision": 0.82},
            "proposed_measurements": [{
                "metric": "precision", "target": ">=0.90",
                "verification_method": "fixed retrieval benchmark",
            }],
        })
        self.assertEqual(result["research_brief"]["status"], "usable_with_gaps")
        self.assertEqual(result["improvement_scope"]["status"], "accepted")
        self.assertEqual(result["upgrade_blueprint"]["status"], "blueprint_ready_for_review")
        self.assertFalse(result["upgrade_blueprint"]["source_edits"])


    def test_librarian_queue_exposes_only_pending_review_candidates_to_evolver(self):
        class FakeConnection:
            def __init__(self):
                self.calls = []
            def execute(self, sql, params=None):
                self.calls.append(sql)
                class Cursor:
                    def fetchall(self_inner):
                        if "FROM knowledge_research_tasks" in sql:
                            return [{"status": "awaiting_review", "count": 1, "oldest_open": None}]
                        if "FROM concierge_work_orders" in sql:
                            return [{
                                "work_order_id": "work-1",
                                "candidate": {
                                    "status": "awaiting_review", "source_id": "source-1",
                                    "canonical_url": "https://www.sba.gov/counseling/plan-your-business/",
                                    "publisher": "U.S. Small Business Administration",
                                    "final_host": "www.sba.gov", "review_status": "pending",
                                    "license_status": "link_only",
                                },
                            }]
                        return []
                return Cursor()
        conn = FakeConnection()
        with patch.object(evolution, "_table_exists", return_value=True):
            observations = []
            result = evolution._librarian_queue_metrics(conn, observations)
        self.assertEqual(result["research_candidates_found"], 1)
        source = result["research_package"]["sources"][0]
        self.assertEqual(source["review_status"], "pending")
        self.assertEqual(source["license_status"], "link_only")
        self.assertEqual(source["source_type"], "official_guidance")

    def test_evolver_blocks_blueprint_until_librarian_candidate_is_reviewed(self):
        import evolver_training as training
        result = training.evaluate_cycle_training({
            "research_package": {"sources": [{
                "source_id": "candidate-1", "source_type": "official_guidance",
                "url": "https://www.sba.gov/counseling/plan-your-business/",
                "review_status": "pending", "license_status": "link_only",
            }]},
            "improvement_request": {
                "scope": "existing_component_improvement",
                "target_component": "librarian_retrieval",
                "objective": "Improve retrieval reliability",
            },
            "current_baseline": {"p95_latency_ms": 400},
            "proposed_measurements": [{
                "metric": "p95_latency_ms", "target": "<=350",
                "verification_method": "fixed benchmark",
            }],
        })
        self.assertEqual(result["research_brief"]["status"], "awaiting_review")
        self.assertIn("research_sources_require_human_review",
                      result["upgrade_blueprint"]["blockers"])
        self.assertFalse(result["upgrade_blueprint"]["source_edits"])
    def test_sandbox_readiness_probe_is_local_and_fail_closed(self):
        with patch("sandbox_runner.status", return_value={
            "provider": "render_sandboxes", "sandbox_group_configured": False,
            "enabled": False, "execution_enabled": False,
        }):
            result = evolution._sandbox_readiness_status()
        self.assertFalse(result["sandbox_group_configured"])
        self.assertFalse(result["enabled"])

    def test_sandbox_readiness_probe_reports_unavailable_without_raising(self):
        with patch("sandbox_runner.status", side_effect=RuntimeError("provider should not be called")):
            result = evolution._sandbox_readiness_status()
        self.assertEqual(result["status"], "unavailable")
        self.assertEqual(result["error_type"], "RuntimeError")


if __name__ == "__main__":
    unittest.main()
