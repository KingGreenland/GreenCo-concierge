import unittest

from ai_workforce_store import (
    enqueue_work_item,
    list_matrix_entries,
    record_heartbeat,
    register_worker,
    route_next_task,
    SAFE_TASK_REF,
    SAFE_WORKER_ID,
)
from ai_workforce import WorkforceValidationError


class WorkforceStoreValidationTests(unittest.TestCase):
    def test_identifier_patterns_reject_sql_fragments(self):
        self.assertIsNone(SAFE_WORKER_ID.fullmatch("worker-1';DROP"))
        self.assertIsNone(SAFE_TASK_REF.fullmatch("task with spaces"))

    def test_worker_registration_rejects_unknown_role_before_database_access(self):
        with self.assertRaises(WorkforceValidationError):
            register_worker("worker-1", "unknown_role")

    def test_worker_registration_does_not_allow_direct_activation(self):
        with self.assertRaises(WorkforceValidationError):
            register_worker("worker-1", "research_information", lifecycle_status="active")

    def test_task_enqueue_rejects_unknown_specialty(self):
        with self.assertRaises(WorkforceValidationError):
            enqueue_work_item("task-1", "research", "unknown_specialty")

    def test_task_enqueue_validates_priority(self):
        with self.assertRaises(WorkforceValidationError):
            enqueue_work_item("task-1", "research", "research", priority=101)

    def test_heartbeat_rejects_invalid_runtime_status(self):
        with self.assertRaises(WorkforceValidationError):
            record_heartbeat("worker-1", "proc-1", "1", "sleeping")

    def test_matrix_query_limit_is_bounded(self):
        with self.assertRaises(WorkforceValidationError):
            list_matrix_entries(limit=501)

    def test_matrix_query_rejects_invalid_worker_filter(self):
        with self.assertRaises(WorkforceValidationError):
            list_matrix_entries(source_worker_id="bad worker id")

    def test_task_router_rejects_invalid_audit_actor(self):
        with self.assertRaises(WorkforceValidationError):
            route_next_task("research", actor_ref="bad actor id")

    def test_task_router_rejects_unknown_specialty(self):
        with self.assertRaises(WorkforceValidationError):
            route_next_task("unknown_specialty")


if __name__ == "__main__":
    unittest.main()
