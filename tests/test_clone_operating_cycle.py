import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import clone_operating_cycle as cycle


class CloneOperatingCycleTests(unittest.TestCase):
    def test_source_manifest_checks_standing_instructions_and_register_task(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "CLONE_STANDING_OPERATING_INSTRUCTIONS.md").write_text(
                cycle.OPERATING_INSTRUCTIONS_VERSION + " index_local_library", encoding="utf-8"
            )
            (root / "CLONE_TASK_EXECUTION_REGISTER.md").write_text(
                cycle.REGISTER_TASK_ID, encoding="utf-8"
            )
            manifest = cycle.verify_source_manifest(root=root)
            self.assertTrue(manifest["verified"])
            self.assertEqual(manifest["register_task_id"], cycle.REGISTER_TASK_ID)

            (root / "CLONE_STANDING_OPERATING_INSTRUCTIONS.md").write_text(
                "wrong version", encoding="utf-8"
            )
            with self.assertRaisesRegex(RuntimeError, "standing_instructions_version_mismatch"):
                cycle.verify_source_manifest(root=root)

    def test_refuses_non_clone_scope_without_enqueue(self):
        enqueue = Mock()
        result = cycle.seed_approved_operating_cycle(enqueue=enqueue, service_scope="master")
        self.assertFalse(result["seeded"])
        self.assertEqual(result["reason"], "not_clone_scope")
        enqueue.assert_not_called()

    @patch.dict("os.environ", {
        "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
        "GREENCO_CLONE_MATRIX_ENABLED": "true",
        "GREENCO_CLONE_MATRIX_ISOLATED": "true",
    })
    @patch("greenco_knowledge_matrix.matrix_connection_check", return_value={"ready": True, "read_only": True})
    def test_seeds_only_the_fixed_safe_index_operation(self, matrix_check):
        enqueue = Mock(return_value={"work_order_id": "test-id", "status": "queued"})
        result = cycle.seed_approved_operating_cycle(enqueue=enqueue, service_scope="clone")
        self.assertTrue(result["seeded"])
        kwargs = enqueue.call_args.kwargs
        self.assertEqual(kwargs["domain"], "knowledge")
        self.assertEqual(kwargs["payload"]["operation"], "index_local_library")
        self.assertEqual(kwargs["idempotency_key"], cycle.SEED_IDEMPOTENCY_KEY)
        self.assertIn(cycle.OPERATING_INSTRUCTIONS_VERSION, kwargs["idempotency_key"])
        self.assertEqual(kwargs["payload"]["register_task_id"], "CLONE-TASK-020")
        self.assertTrue(result["source_manifest"]["verified"])
        self.assertEqual(
            kwargs["payload"]["operating_instructions_version"],
            cycle.OPERATING_INSTRUCTIONS_VERSION,
        )
        self.assertFalse(kwargs["requires_approval"])
        self.assertEqual(kwargs["required_capabilities"], [
            "knowledge_matrix_index", "knowledge_retrieval", "research_task_intake"
        ])

    @patch.dict("os.environ", {
        "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
        "GREENCO_CLONE_MATRIX_ENABLED": "false",
        "GREENCO_CLONE_MATRIX_ISOLATED": "true",
    }, clear=True)
    def test_seed_fails_closed_until_matrix_is_verified(self):
        enqueue = Mock()
        result = cycle.seed_approved_operating_cycle(enqueue=enqueue, service_scope="clone")
        self.assertFalse(result["seeded"])
        self.assertEqual(result["reason"], "matrix_access_not_verified")
        enqueue.assert_not_called()

    @patch.dict("os.environ", {
        "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
        "GREENCO_CLONE_MATRIX_ENABLED": "true",
        "GREENCO_CLONE_MATRIX_ISOLATED": "true",
    })
    def test_queue_error_is_reported_without_claiming_success(self):
        result = cycle.seed_approved_operating_cycle(
            enqueue=Mock(side_effect=RuntimeError("private connection detail")),
            service_scope="clone",
            matrix_check=lambda: {"ready": True, "read_only": True},
        )
        self.assertFalse(result["seeded"])
        self.assertEqual(result["reason"], "queue_unavailable")
        self.assertEqual(result["error_code"], "RuntimeError")
        self.assertNotIn("private connection detail", str(result))

    def test_readiness_requires_exact_clone_identity_and_database(self):
        inventory = {"read_only": True, "entries": [], "legacy_unscoped_present": False}
        ok = cycle.verify_clone_queue_readiness(
            service_id=cycle.CLONE_SERVICE_ID,
            database_ping=lambda: True,
            scope_inventory=lambda: inventory,
            matrix_enabled=True,
            matrix_check=lambda: {"ready": True, "read_only": True},
        )
        self.assertTrue(ok["ready"])
        self.assertFalse(ok["master_claims_allowed"])
        self.assertFalse(ok["legacy_claims_allowed"])
        denied = cycle.verify_clone_queue_readiness(
            service_id="master-service",
            database_ping=lambda: True,
            scope_inventory=lambda: inventory,
        )
        self.assertFalse(denied["ready"])
        self.assertEqual(denied["reason"], "not_clone_service")

    @patch("greenco_knowledge_matrix.matrix_connection_check", return_value={"ready": True, "read_only": True})
    def test_readiness_uses_default_matrix_checker_when_not_injected(self, matrix_check):
        result = cycle.verify_clone_queue_readiness(
            service_id=cycle.CLONE_SERVICE_ID,
            database_ping=lambda: True,
            scope_inventory=lambda: {"read_only": True, "entries": []},
            matrix_enabled=True,
        )
        self.assertTrue(result["ready"])
        matrix_check.assert_called_once_with()

    def test_readiness_fails_closed_when_matrix_schema_is_not_ready(self):
        result = cycle.verify_clone_queue_readiness(
            service_id=cycle.CLONE_SERVICE_ID,
            database_ping=lambda: True,
            matrix_enabled=True,
            matrix_check=lambda: {"ready": False, "read_only": True, "missing_tables": ["knowledge_chunks"]},
            scope_inventory=lambda: {"read_only": True, "entries": []},
        )
        self.assertFalse(result["ready"])
        self.assertEqual(result["reason"], "matrix_schema_unavailable")

    def test_readiness_fails_closed_on_unrecognized_queue_scope(self):
        result = cycle.verify_clone_queue_readiness(
            service_id=cycle.CLONE_SERVICE_ID,
            database_ping=lambda: True,
            scope_inventory=lambda: {
                "read_only": True,
                "entries": [{"service_scope": "unclassified"}],
            },
            matrix_enabled=True,
            matrix_check=lambda: {"ready": True, "read_only": True},
        )
        self.assertFalse(result["ready"])
        self.assertEqual(result["reason"], "unexpected_queue_scope")

    def test_readiness_fails_closed_on_database_or_audit_failure(self):
        inventory = {"read_only": True, "entries": []}
        no_db = cycle.verify_clone_queue_readiness(
            service_id=cycle.CLONE_SERVICE_ID,
            database_ping=lambda: False,
            scope_inventory=lambda: inventory,
            matrix_enabled=True,
        )
        self.assertEqual(no_db["reason"], "database_unavailable")
        no_audit = cycle.verify_clone_queue_readiness(
            service_id=cycle.CLONE_SERVICE_ID,
            database_ping=lambda: True,
            scope_inventory=lambda: {},
            matrix_enabled=True,
            matrix_check=lambda: {"ready": True, "read_only": True},
        )
        self.assertEqual(no_audit["reason"], "scope_audit_unavailable")


    def test_readiness_refuses_matrix_access_until_explicit_gate_is_enabled(self):
        ping = Mock(return_value=True)
        audit = Mock(return_value={"read_only": True, "entries": []})
        result = cycle.verify_clone_queue_readiness(
            service_id=cycle.CLONE_SERVICE_ID,
            database_ping=ping,
            scope_inventory=audit,
            matrix_enabled=False,
        )
        self.assertFalse(result["ready"])
        self.assertEqual(result["reason"], "clone_matrix_gate_disabled")
        ping.assert_not_called()
        audit.assert_not_called()


if __name__ == "__main__":
    unittest.main()
