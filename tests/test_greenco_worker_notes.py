import unittest
import uuid

import database
import coordinator_work_orders
import greenco_ai_registry
import greenco_worker_notes


class WorkerNoteUnitTests(unittest.TestCase):
    def test_note_requires_valid_event_and_bounded_fields(self):
        with self.assertRaises(greenco_worker_notes.WorkerNoteError):
            greenco_worker_notes.normalize_note(
                work_order_id="not-a-uuid", worker_id="worker", event_type="started",
                domain="engineering", summary="started",
            )
        with self.assertRaises(greenco_worker_notes.WorkerNoteError):
            greenco_worker_notes.normalize_note(
                work_order_id=str(uuid.uuid4()), worker_id="worker", event_type="executed_shell",
                domain="engineering", summary="started",
            )

    def test_note_redacts_secrets_and_personal_identifiers(self):
        note = greenco_worker_notes.normalize_note(
            work_order_id=str(uuid.uuid4()), worker_id="worker-1",
            event_type="completed", domain="engineering",
            summary="Completed; token=hidden contact person@example.test",
            evidence_ref="report: password=hidden",
            details={"api_key": "hidden", "contact": "person@example.test"},
        )
        self.assertNotIn("hidden", note["summary"])
        self.assertNotIn("person@example.test", note["summary"])
        self.assertNotIn("hidden", note["evidence_ref"])
        self.assertEqual(note["details"]["api_key"], "[REDACTED]")
        self.assertNotIn("person@example.test", note["details"]["contact"])

    def test_note_does_not_invent_specialist_identity(self):
        note = greenco_worker_notes.normalize_note(
            work_order_id=str(uuid.uuid4()), worker_id="coordinator-instance",
            event_type="started", domain="engineering", summary="Started validation",
        )
        self.assertIsNone(note["specialist_ai_id"])
        self.assertEqual(note["worker_id"], "coordinator-instance")


@unittest.skipUnless(database.database_url(), "requires disposable PostgreSQL")
class WorkerNotePostgresTests(unittest.TestCase):
    def test_worker_note_is_persisted_and_reported_to_librarian_audit(self):
        ai_id = "worker-note-test-" + uuid.uuid4().hex[:16]
        greenco_ai_registry.register_ai({
            "ai_id": ai_id, "name": "Worker note fixture", "role": "test",
            "working_as": "test fixture", "domain": "engineering", "capabilities": [],
        })
        coordinator_work_orders.initialize()
        work_id = str(uuid.uuid4())
        coordinator_work_orders.PostgresWorkOrderStore().enqueue({
            "work_order_id": work_id,
            "idempotency_key": "worker-note-test:" + work_id,
            "source": "test",
            "domain": "engineering",
            "objective": "Test worker note persistence",
            "required_capabilities": ["component_contract_validation"],
            "payload": {"ai_id": ai_id},
        })
        result = greenco_worker_notes.record_note(
            work_order_id=work_id, worker_id="test-coordinator",
            specialist_ai_id=ai_id, event_type="completed", domain="engineering",
            summary="Integration validation test completed",
            evidence_ref="test-report:integration",
            details={"completion_kind": "unit_acceptance"},
        )
        self.assertTrue(result["matrix_reported"])
        notes = greenco_worker_notes.list_notes(specialist_ai_id=ai_id, work_order_id=work_id)
        self.assertEqual(len(notes), 1)
        self.assertEqual(notes[0]["event_type"], "completed")
        self.assertEqual(notes[0]["evidence_ref"], "test-report:integration")
        with database.connection() as conn:
            audit = conn.execute(
                "SELECT action,object_type,object_ref FROM knowledge_access_audit WHERE object_ref=%s ORDER BY created_at DESC LIMIT 1",
                (work_id,),
            ).fetchone()
        self.assertEqual(audit["action"], "worker_note_completed")
        self.assertEqual(audit["object_type"], "work_order")


if __name__ == "__main__":
    unittest.main()
