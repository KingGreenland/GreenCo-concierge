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
            patch.dict("os.environ", {
                "RENDER_SERVICE_ID": worker.CLONE_SERVICE_ID,
                "GREENCO_CLONE_MATRIX_ISOLATED": "true",
                "GREENCO_CLONE_MATRIX_ENABLED": "true",
            }),
            patch.object(worker.database, "database_writes_enabled", return_value=True),
            patch.object(worker.matrix, "ensure_schema"),
            patch.object(worker.database, "connection", side_effect=connection),
            patch.object(worker.matrix, "search", return_value=evidence),
        ):
            result = worker.process_one_task()
        return result, statements

    @patch.dict("os.environ", {
        "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
        "GREENCO_CLONE_MATRIX_ISOLATED": "true",
        "GREENCO_CLONE_MATRIX_ENABLED": "false",
    })
    @patch("greenco_knowledge_research_worker.database.connection")
    def test_worker_refuses_queue_writes_when_matrix_access_gate_is_closed(self, connection):
        result = worker.process_one_task()
        self.assertEqual(result, {
            "processed": False, "reason": "clone_matrix_access_gate_disabled"
        })
        connection.assert_not_called()

    @patch.dict("os.environ", {
        "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
        "GREENCO_CLONE_MATRIX_ISOLATED": "true",
        "GREENCO_CLONE_MATRIX_ENABLED": "true",
    })
    @patch("greenco_knowledge_research_worker.database.database_writes_enabled", return_value=False)
    @patch("greenco_knowledge_research_worker.database.connection")
    def test_worker_refuses_queue_access_without_verified_database_identity(self, connection, db_gate):
        result = worker.process_one_task()
        self.assertEqual(result, {
            "processed": False, "reason": "clone_database_isolation_not_verified"
        })
        connection.assert_not_called()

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

    def test_empty_queue_is_a_noop(self):
        statements = []
        @contextmanager
        def connection():
            yield Connection(None, statements)
        with patch.dict("os.environ", {
            "RENDER_SERVICE_ID": worker.CLONE_SERVICE_ID,
            "GREENCO_CLONE_MATRIX_ISOLATED": "true",
            "GREENCO_CLONE_MATRIX_ENABLED": "true",
        }), patch.object(worker.database, "database_writes_enabled", return_value=True), patch.object(worker.matrix, "ensure_schema"), patch.object(
            worker.database, "connection", side_effect=connection
        ):
            result = worker.process_one_task()
        self.assertEqual(result, {"processed": False, "reason": "queue_empty"})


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
