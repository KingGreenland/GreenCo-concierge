import uuid
import unittest
from unittest import mock

import database
import greenco_ai_registry
import coordinator_incident_recorder as recorder


class CoordinatorIncidentRecorderPostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not database.database_url():
            raise unittest.SkipTest("Disposable PostgreSQL is required for incident-recorder acceptance.")
        greenco_ai_registry.ensure_schema()
        greenco_ai_registry.register_core_components()
        recorder.ensure_schema()
        for ai_id in set(recorder.SPECIALIST_ROLE_MAP.values()):
            greenco_ai_registry.record_heartbeat(
                ai_id, note="Incident-recorder acceptance fixture",
                presence={"current_activity":"PostgreSQL acceptance fixture"}
            )

    def activate(self):
        return recorder.activate_critical_incident(
            title="Test Matrix routing outage",
            scope={"service":"greenco-concierge-evolution-test",
                   "components":["knowledge-matrix","librarian-routing"],
                   "impact":"test-only"},
            evidence_refs=["test://matrix/status/1"],
            declared_by="owner@example.test",
            idempotency_key="incident-test:" + str(uuid.uuid4()),
            confirmation=recorder.ACTIVATION_CONFIRMATION,
        )

    def test_activation_creates_six_direct_commands_without_routine_work_orders(self):
        result = self.activate()
        self.assertEqual(result["incident"]["incident_type"], recorder.INCIDENT_TYPE)
        self.assertEqual(result["incident"]["status"], "active")
        self.assertEqual(len(result["commands"]), 6)
        self.assertEqual({x["target_role"] for x in result["commands"]}, set(recorder.SPECIALIST_ROLE_MAP))
        self.assertEqual({x["target_ai_id"] for x in result["commands"]}, set(recorder.SPECIALIST_ROLE_MAP.values()))
        self.assertFalse(result["uses_routine_work_order_queue"])
        with database.connection() as conn:
            work_items = conn.execute(
                "SELECT COUNT(*) AS count FROM greenco_ai_emergency_work_items WHERE incident_id=%s::uuid",
                (result["incident"]["incident_id"],),
            ).fetchone()["count"]
        self.assertEqual(work_items, 6)
        for ai_id in set(recorder.SPECIALIST_ROLE_MAP.values()):
            own_items = recorder.list_agent_emergency_work_items(ai_id)
            self.assertIn(ai_id, [item["ai_id"] for item in own_items])

    def test_event_sink_failure_does_not_block_specialist_dispatch(self):
        with database.connection() as conn:
            conn.execute("""
                CREATE OR REPLACE FUNCTION test_reject_incident_event_insert()
                RETURNS trigger AS $$
                BEGIN
                    RAISE EXCEPTION 'simulated event-sink outage';
                END;
                $$ LANGUAGE plpgsql
            """)
            conn.execute("""
                CREATE TRIGGER test_reject_incident_event_insert
                BEFORE INSERT ON greenco_critical_incident_events
                FOR EACH ROW EXECUTE FUNCTION test_reject_incident_event_insert()
            """)
        try:
            result = self.activate()
            self.assertEqual(len(result["commands"]), 6)
            self.assertEqual(result["event_log_outbox_pending"], 7)
            self.assertFalse(result["uses_routine_work_order_queue"])
        finally:
            with database.connection() as conn:
                conn.execute("DROP TRIGGER IF EXISTS test_reject_incident_event_insert ON greenco_critical_incident_events")
                conn.execute("DROP FUNCTION IF EXISTS test_reject_incident_event_insert()")
        self.assertEqual(recorder.flush_pending_events(), 7)
        detail = recorder.get_incident(result["incident"]["incident_id"])
        self.assertEqual(detail["event_log_outbox_pending"], 0)
        self.assertGreaterEqual(len(detail["events"]), 7)


    def test_activation_is_explicit_and_idempotent(self):
        key = "incident-idempotency:" + str(uuid.uuid4())
        kwargs = {
            "title":"Explicit activation test",
            "scope":{"service":"test","impact":"none"},
            "evidence_refs":[],
            "declared_by":"owner@example.test",
            "idempotency_key":key,
            "confirmation":recorder.ACTIVATION_CONFIRMATION,
        }
        first = recorder.activate_critical_incident(**kwargs)
        second = recorder.activate_critical_incident(**kwargs)
        self.assertEqual(first["incident"]["incident_id"], second["incident"]["incident_id"])
        self.assertEqual(len(second["commands"]), 6)
        kwargs["confirmation"] = "not confirmed"
        with self.assertRaises(recorder.IncidentRecorderError):
            recorder.activate_critical_incident(**kwargs)

    def test_only_assigned_specialist_can_claim_and_report(self):
        result = self.activate()
        command = result["commands"][0]
        target = command["target_ai_id"]
        claimed = recorder.claim_commands(target, limit=5, incident_id=result["incident"]["incident_id"])
        self.assertEqual(len(claimed), 1)
        self.assertEqual(claimed[0]["command_id"], command["command_id"])
        wrong_ai = next(x for x in recorder.SPECIALIST_ROLE_MAP.values() if x != target)
        with self.assertRaises(recorder.IncidentRecorderError):
            recorder.record_command_result(
                command_id=command["command_id"], ai_id=wrong_ai, status="completed",
                message="Unauthorized test result", idempotency_key="wrong-ai"
            )
        updated = recorder.record_command_result(
            command_id=command["command_id"], ai_id=target, status="completed",
            message="Bounded specialist acceptance result", idempotency_key="result-1",
            evidence_refs=["test://evidence/1"],
        )
        self.assertEqual(updated["status"], "completed")

    def test_clearance_is_catalog_scoped_and_never_executes(self):
        result = self.activate()
        incident_id = result["incident"]["incident_id"]
        clearance = recorder.issue_clearance(
            incident_id=incident_id,
            action_id="inspect_matrix_status",
            authorized_role="librarian",
            target_scope={"component":"knowledge-matrix","tenant":"test-only"},
            preconditions="Owner confirmed current incident scope.",
            expected_effect="Read-only Matrix status evidence.",
            stop_threshold="Stop if query would mutate data or expose credentials.",
            rollback_or_recovery="No mutation; stop the inspection.",
            evidence_reference="test://evidence/matrix-status",
            issued_by="owner@example.test",
            idempotency_key="clearance-1",
        )
        self.assertFalse(clearance["executed"])
        self.assertTrue(clearance["clearance_recorded"])
        self.assertEqual(clearance["clearance"]["mode"], "read_only")
        with self.assertRaises(recorder.IncidentRecorderError):
            recorder.issue_clearance(
                incident_id=incident_id, action_id="delete_database",
                authorized_role="librarian", target_scope={"component":"database"},
                preconditions="x", expected_effect="x", stop_threshold="x",
                rollback_or_recovery="x", evidence_reference="test://evidence",
                issued_by="owner@example.test", idempotency_key="clearance-2",
            )

    def test_event_timeline_is_append_only(self):
        result = self.activate()
        incident_id = result["incident"]["incident_id"]
        with database.connection() as conn:
            event = conn.execute(
                "SELECT event_id::text AS event_id FROM greenco_critical_incident_events WHERE incident_id=%s::uuid LIMIT 1",
                (incident_id,),
            ).fetchone()
        self.assertIsNotNone(event)
        with self.assertRaises(Exception):
            with database.connection() as conn:
                conn.execute(
                    "UPDATE greenco_critical_incident_events SET payload='{}'::jsonb WHERE event_id=%s::uuid",
                    (event["event_id"],),
                )
        detail = recorder.get_incident(incident_id)
        self.assertTrue(detail["event_log_append_only"])
        self.assertGreaterEqual(len(detail["events"]), 7)

    def test_stand_down_requires_all_roles_and_independent_acceptance(self):
        result = self.activate()
        incident_id = result["incident"]["incident_id"]
        with self.assertRaises(recorder.IncidentRecorderError):
            recorder.stand_down_incident(
                incident_id=incident_id,
                final_report={"recovery":"premature"},
                closed_by="owner@example.test",
            )
        for role, ai_id in recorder.SPECIALIST_ROLE_MAP.items():
            claimed = recorder.claim_commands(ai_id, limit=5, incident_id=incident_id)
            command = next(x for x in claimed if x["incident_id"] == incident_id)
            recorder.record_command_result(
                command_id=command["command_id"], ai_id=ai_id, status="completed",
                message="Independent role acceptance: " + role,
                idempotency_key="complete-" + role,
            )
        closed = recorder.stand_down_incident(
            incident_id=incident_id,
            final_report={"recovery":"verified in disposable PostgreSQL",
                          "qa":"passed","operations":"stable"},
            closed_by="owner@example.test",
        )
        self.assertEqual(closed["incident"]["status"], "closed")
        self.assertEqual(closed["stand_down_event_persistence"], "durable")
        self.assertEqual(closed["incident"]["incident_type"], recorder.INCIDENT_TYPE)


if __name__ == "__main__":
    unittest.main()
