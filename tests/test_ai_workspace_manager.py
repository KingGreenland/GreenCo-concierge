import unittest
from contextlib import contextmanager
from unittest.mock import patch

import ai_workspace_manager as manager


class WorkspaceCapacityPolicyTests(unittest.TestCase):
    def healthy(self, **overrides):
        data = {
            "available": True, "fresh": True, "health_state": "healthy",
            "database_latency_ms": 80, "http_latency_p95_ms": 180,
            "queued_work_orders": 0, "processing_work_orders": 0,
            "dead_letter_work_orders": 0, "avg_queue_wait_seconds": 0, "http_error_rate": 0.0,
        }
        data.update(overrides)
        return data

    def test_missing_or_stale_metrics_never_scale(self):
        for data in (
            {"available": False},
            self.healthy(fresh=False),
            self.healthy(http_latency_p95_ms=None),
        ):
            result = manager.decide_capacity(data, current_concurrency=2)
            self.assertEqual(result["decision"], "hold")
            self.assertFalse(result["create_burst_workspace"])

    def test_scale_up_requires_backlog_and_fast_site_and_database(self):
        result = manager.decide_capacity(self.healthy(
            queued_work_orders=25, avg_queue_wait_seconds=90,
        ), current_concurrency=2)
        self.assertEqual(result["decision"], "scale_up")
        self.assertEqual(result["desired_concurrency"], 3)
        self.assertTrue(result["create_burst_workspace"])

    def test_degraded_site_or_database_scales_down_not_up(self):
        for metrics in (
            self.healthy(queued_work_orders=100, avg_queue_wait_seconds=900, http_latency_p95_ms=1800),
            self.healthy(queued_work_orders=100, avg_queue_wait_seconds=900, database_latency_ms=700),
            self.healthy(queued_work_orders=100, avg_queue_wait_seconds=900, health_state="degraded"),
            self.healthy(queued_work_orders=100, avg_queue_wait_seconds=900, dead_letter_work_orders=1),
            self.healthy(queued_work_orders=100, avg_queue_wait_seconds=900, http_error_rate=0.08),
        ):
            result = manager.decide_capacity(metrics, current_concurrency=3)
            self.assertEqual(result["decision"], "scale_down")
            self.assertFalse(result["create_burst_workspace"])
            self.assertEqual(result["desired_concurrency"], 2)

    def test_scale_down_requires_sustained_low_load_and_fast_site(self):
        result = manager.decide_capacity(self.healthy(), current_concurrency=3, low_load_seconds=901)
        self.assertEqual(result["decision"], "scale_down")
        self.assertEqual(result["desired_concurrency"], 2)

    def test_no_scale_down_while_work_is_processing(self):
        result = manager.decide_capacity(self.healthy(processing_work_orders=1), current_concurrency=3,
                                         low_load_seconds=3600)
        self.assertEqual(result["decision"], "hold")

    def test_http_error_rate_above_two_percent_blocks_scale_up(self):
        result = manager.decide_capacity(self.healthy(
            queued_work_orders=25, avg_queue_wait_seconds=90, http_error_rate=0.03,
        ), current_concurrency=2)
        self.assertEqual(result["decision"], "hold")
        self.assertFalse(result["create_burst_workspace"])

    def test_workspace_creation_rejects_unrelated_creator(self):
        with self.assertRaises(manager.WorkspaceError):
            manager.ensure_ai_workspace("greenco-librarian", created_by_ai_id="unregistered-ai")

    def test_invalid_note_type_is_rejected_before_database_access(self):
        with self.assertRaises(manager.WorkspaceError):
            manager.record_note("greenco-librarian", "test note", note_type="unknown")


    def test_record_note_writes_durable_librarian_outbox_entry(self):
        note_id = "00000000-0000-4000-8000-000000000123"
        statements = []

        class Cursor:
            def fetchone(self):
                return {"note_id": note_id, "recorded_at": None}

        class Connection:
            def execute(self, sql, args=None):
                statements.append((sql, args))
                return Cursor()

        @contextmanager
        def fake_connection():
            yield Connection()

        with patch.object(manager, "ensure_ai_workspace", return_value={
            "workspace_id": "00000000-0000-4000-8000-000000000456",
        }), patch.object(manager.database, "connection", fake_connection), \
             patch("coordinator_work_orders.enqueue_work_order") as trigger:
            result = manager.record_note("greenco-librarian", "A durable progress note.")
        self.assertEqual(result["knowledge_filing_state"], "pending")
        self.assertEqual(result["librarian_trigger"], "queued")
        self.assertTrue(any("INSERT INTO greenco_ai_knowledge_outbox" in sql for sql, _ in statements))
        self.assertNotIn("ai_id", trigger.call_args.kwargs["payload"])

    def test_other_ai_cannot_read_another_agents_work_items(self):
        with self.assertRaises(manager.WorkspaceError):
            manager.list_work_items("greenco-librarian", requester_ai_id="greenco-creator-agent")

    def test_other_ai_cannot_read_another_agents_notes(self):
        with self.assertRaises(manager.WorkspaceError):
            manager.list_work_notes("greenco-librarian", requester_ai_id="greenco-creator-agent")

    def test_only_master_concierge_can_reconcile_capacity(self):
        with self.assertRaises(manager.WorkspaceError):
            manager.reconcile_capacity(requester_ai_id="greenco-librarian", metrics=self.healthy())

    def test_manager_requires_explicit_isolated_database_label_and_expected_name(self):
        with patch.dict("os.environ", {
            "GREENCO_AI_WORKSPACES_ENABLED": "true",
            "RENDER_SERVICE_ID": manager.SERVICE_ID,
            "DATABASE_URL": "postgresql://test",
        }, clear=True):
            self.assertFalse(manager.enabled())

    def test_database_identity_must_match_explicit_expected_name(self):
        from contextlib import contextmanager

        class Cursor:
            def fetchone(self):
                return {"database_name": "greenco_isolated_test"}

        class Connection:
            def execute(self, sql):
                self.sql = sql
                return Cursor()

        @contextmanager
        def fake_connection():
            yield Connection()

        with patch.dict("os.environ", {
            "GREENCO_DATABASE_ENVIRONMENT": "isolated-test",
            "GREENCO_AI_WORKSPACES_EXPECTED_DATABASE": "greenco_isolated_test",
        }, clear=True):
            with patch.object(manager.database, "connection", fake_connection):
                self.assertTrue(manager._verify_isolated_database())

    def test_manager_is_restricted_to_isolated_development_service(self):
        with patch.dict("os.environ", {
            "GREENCO_AI_WORKSPACES_ENABLED": "true",
            "RENDER_SERVICE_ID": "production-service",
            "DATABASE_URL": "postgresql://test",
        }, clear=True):
            self.assertFalse(manager.enabled())


if __name__ == "__main__":
    unittest.main()
