import unittest
from contextlib import contextmanager
from unittest.mock import patch

import greenco_knowledge_research_worker as worker


class Cursor:
    def __init__(self, row=None):
        self.row = row

    def fetchone(self):
        return self.row


class Connection:
    def __init__(self, task=None, statements=None):
        self.task = task
        self.statements = statements if statements is not None else []

    def execute(self, sql, args=None):
        self.statements.append((sql, args))
        if "RETURNING task.task_id" in sql:
            return Cursor(self.task)
        return Cursor()


class ResearchWorkerTests(unittest.TestCase):
    def _run(self, evidence):
        statements = []
        task = {
            "task_id": "00000000-0000-0000-0000-000000000001",
            "query_text": "PostgreSQL retrieval",
            "jurisdiction_code": None,
            "requested_by": "test",
            "priority": 50,
        }
        connections = [Connection(task, statements), Connection(None, statements)]

        @contextmanager
        def connection():
            yield connections.pop(0)

        with (
            patch.object(worker.matrix, "ensure_schema"),
            patch.object(worker.database, "connection", side_effect=connection),
            patch.object(worker.matrix, "search", return_value=evidence),
        ):
            result = worker.process_one_task()
        return result, statements

    def test_evidence_routes_task_to_human_review_not_completed(self):
        result, statements = self._run([{
            "title": "PostgreSQL guide", "source": "https://example.org/pg",
            "source_id": "source-1", "chunk_id": "chunk-1",
            "authority_level": "official_guidance",
        }])
        self.assertEqual(result["status"], "awaiting_review")
        self.assertEqual(result["evidence_count"], 1)
        updates = [sql for sql, _ in statements if "UPDATE knowledge_research_tasks" in sql]
        self.assertTrue(any("status=%s" in sql for sql in updates))
        self.assertFalse(any("'completed'" in sql for sql in updates))

    def test_no_local_evidence_blocks_task_without_claiming_research_done(self):
        result, statements = self._run([])
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["evidence_count"], 0)
        self.assertFalse(any("'completed'" in sql for sql, _ in statements))

    def test_transient_errors_retry_then_fail_after_maximum_attempts(self):
        for attempt_count, expected_status in ((2, "queued"), (worker.MAX_ATTEMPTS, "failed")):
            with self.subTest(attempt_count=attempt_count):
                statements = []
                task = {
                    "task_id": "00000000-0000-0000-0000-000000000001",
                    "query_text": "PostgreSQL retrieval",
                    "jurisdiction_code": None,
                    "requested_by": "test",
                    "priority": 50,
                    "attempt_count": attempt_count,
                }
                connections = [Connection(task, statements), Connection(None, statements)]

                @contextmanager
                def connection():
                    yield connections.pop(0)

                with (
                    patch.object(worker.matrix, "ensure_schema"),
                    patch.object(worker.database, "connection", side_effect=connection),
                    patch.object(worker.matrix, "search", side_effect=RuntimeError("private error detail")),
                    self.assertRaises(RuntimeError),
                ):
                    worker.process_one_task()
                updates = [
                    (sql, args) for sql, args in statements
                    if "SET status=%s, result_summary=%s, last_error_code=%s" in sql
                ]
                self.assertEqual(len(updates), 1)
                self.assertEqual(updates[0][1][0], expected_status)
                self.assertEqual(updates[0][1][2], "RuntimeError")
                self.assertNotIn("private error detail", str(updates[0][1]))

    def test_empty_queue_is_a_noop(self):
        statements = []
        @contextmanager
        def connection():
            yield Connection(None, statements)
        with patch.object(worker.matrix, "ensure_schema"), patch.object(
            worker.database, "connection", side_effect=connection
        ):
            result = worker.process_one_task()
        self.assertEqual(result, {"processed": False, "reason": "queue_empty"})


    def test_worker_activation_is_platform_independent_and_feature_flagged(self):
        import os

        class FakeThread:
            def __init__(self, **kwargs):
                self.kwargs = kwargs
                self.started = False

            def start(self):
                self.started = True

            def is_alive(self):
                return self.started

            def join(self, timeout=None):
                return None

        with patch.dict(os.environ, {"GREENCO_KNOWLEDGE_RESEARCH_WORKER_ENABLED": "true"}, clear=True):
            with (
                patch.object(worker.database, "database_url", return_value="postgresql://configured"),
                patch.object(worker.database, "ping", return_value=True),
                patch.object(worker.threading, "Thread", FakeThread),
            ):
                result = worker.start()
                self.assertTrue(result["started"])
                self.assertNotIn("RENDER_SERVICE_ID", os.environ)
                worker.stop()
        worker._worker_thread = None

    def test_worker_refuses_to_start_when_database_is_unavailable(self):
        import os
        with patch.dict(os.environ, {"GREENCO_KNOWLEDGE_RESEARCH_WORKER_ENABLED": "true"}, clear=True):
            with (
                patch.object(worker.database, "database_url", return_value="postgresql://configured"),
                patch.object(worker.database, "ping", return_value=False),
            ):
                self.assertEqual(worker.start(), {"started": False, "reason": "database_unavailable"})

    def test_worker_remains_disabled_without_explicit_feature_flag(self):
        import os
        with patch.dict(os.environ, {}, clear=True):
            with patch.object(worker.database, "database_url", return_value="postgresql://configured"), patch.object(worker.database, "ping", return_value=True):
                self.assertEqual(worker.start(), {"started": False, "reason": "feature_flag_disabled"})

    def test_librarian_adapter_exposes_queue_triage_operation(self):
        import greenco_knowledge_matrix as knowledge_matrix
        with patch(
            "greenco_knowledge_research_worker.run_once",
            return_value={"processed": False, "reason": "queue_empty"},
        ) as run_once:
            result = knowledge_matrix.build_worker_adapter()({
                "work_order_id": "test-work-order",
                "payload": {"operation": "process_research_queue"},
            })
        run_once.assert_called_once_with()
        self.assertTrue(result["verified"])
        self.assertEqual(result["completion_kind"], "research_queue_triage")
        self.assertEqual(result["result"]["reason"], "queue_empty")


if __name__ == "__main__":
    unittest.main()
