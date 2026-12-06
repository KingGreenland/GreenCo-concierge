import unittest
from contextlib import contextmanager
from unittest.mock import patch

import greenco_ai_registry as registry


class FakeRegistryDatabase:
    def __init__(self, url="postgresql://test/greenco"):
        self.url = url
        self.initialize_calls = 0
        self.connection_calls = 0
        self.fail_initialize_once = False
        self.executed = []

    def database_url(self):
        return self.url

    def initialize_once(self):
        self.initialize_calls += 1
        if self.fail_initialize_once:
            self.fail_initialize_once = False
            raise RuntimeError("temporary database initialization failure")

    @contextmanager
    def connection(self):
        self.connection_calls += 1
        yield self

    def execute(self, statement, params=None):
        self.executed.append((statement, params))
        return FakeRegistryCursor()


class FakeRegistryCursor:
    def fetchone(self):
        return None


class GreenCoAIRegistryValidationTests(unittest.TestCase):
    def test_registry_schema_setup_runs_once_per_database_url(self):
        fake = FakeRegistryDatabase()
        previous = registry._SCHEMA_READY_DATABASE_URL
        registry._SCHEMA_READY_DATABASE_URL = None
        self.addCleanup(setattr, registry, "_SCHEMA_READY_DATABASE_URL", previous)
        with patch.object(registry, "_database", return_value=fake):
            registry.ensure_schema()
            registry.ensure_schema()
        self.assertEqual(fake.initialize_calls, 1)
        self.assertEqual(fake.connection_calls, 1)
        self.assertTrue(any("pg_advisory_xact_lock" in sql for sql, _ in fake.executed))
        self.assertTrue(any("self_report" in sql for sql, _ in fake.executed))

    def test_registry_schema_setup_retries_after_initialization_failure(self):
        fake = FakeRegistryDatabase()
        fake.fail_initialize_once = True
        previous = registry._SCHEMA_READY_DATABASE_URL
        registry._SCHEMA_READY_DATABASE_URL = None
        self.addCleanup(setattr, registry, "_SCHEMA_READY_DATABASE_URL", previous)
        with patch.object(registry, "_database", return_value=fake):
            with self.assertRaises(RuntimeError):
                registry.ensure_schema()
            registry.ensure_schema()
            registry.ensure_schema()
        self.assertEqual(fake.initialize_calls, 2)
        self.assertEqual(fake.connection_calls, 1)

    def test_rejects_invalid_ai_identifier(self):
        with self.assertRaises(registry.AIRegistryError):
            registry.register_ai({
                "ai_id": "not a valid id",
                "name": "Test AI",
                "role": "Test role",
            })

    def test_rejects_unknown_availability_state(self):
        with self.assertRaises(registry.AIRegistryError):
            registry.update_availability("test-ai", "running")

    def test_rejects_duplicate_capabilities(self):
        with self.assertRaises(registry.AIRegistryError):
            registry.register_ai({
                "ai_id": "test-ai",
                "name": "Test AI",
                "role": "Test role",
                "capabilities": ["research", "research"],
            })

    def test_rejects_unbounded_list_limit(self):
        with self.assertRaises(registry.AIRegistryError):
            registry.list_ais(limit=501)

    def test_rejects_invalid_event_limit(self):
        with self.assertRaises(registry.AIRegistryError):
            registry.list_events(limit=0)

    def test_core_inventory_is_seeded_as_unverified_components(self):
        ids = {item["ai_id"] for item in registry.CORE_AI_COMPONENTS}
        self.assertIn("greenco-master-concierge", ids)
        self.assertIn("greenco-master-control", ids)
        self.assertIn("greenco-coordination-ai", ids)
        self.assertIn("greenco-conversation-ai", ids)
        self.assertIn("greenco-program-evolution-ai", ids)
        self.assertIn("greenco-fix-coding-ai", ids)
        self.assertIn("greenco-program-creation-ai", ids)
        self.assertIn("greenco-librarian", ids)
        self.assertIn("greenco-creator-agent", ids)
        self.assertIn("greenco-video-evolution-ai", ids)
        self.assertEqual(len(registry.CORE_AI_COMPONENTS), 12)
        self.assertTrue(all(item["module_ref"] for item in registry.CORE_AI_COMPONENTS))

    def test_test_deployment_is_not_counted_as_a_second_ai(self):
        ids = {item["ai_id"] for item in registry.CORE_AI_COMPONENTS}
        self.assertTrue(registry.is_deployment_only_identity("greenco-concierge-evolution-test"))
        self.assertNotIn("greenco-concierge-evolution-test", ids)
        self.assertFalse(registry.is_deployment_only_identity("greenco-master-concierge"))

    def test_self_report_rejects_unknown_operational_state(self):
        with self.assertRaises(registry.AIRegistryError):
            registry.report_self_status("test-ai", {
                "operational_state": "running",
                "evolution_state": "new",
                "implementation_state": "functional",
            })

    def test_self_report_rejects_unknown_evolution_state(self):
        with self.assertRaises(registry.AIRegistryError):
            registry.report_self_status("test-ai", {
                "operational_state": "idle",
                "evolution_state": "learning",
                "implementation_state": "functional",
            })

    def test_self_report_rejects_unknown_implementation_state(self):
        with self.assertRaises(registry.AIRegistryError):
            registry.report_self_status("test-ai", {
                "operational_state": "idle",
                "evolution_state": "new",
                "implementation_state": "imaginary",
            })

    def test_availability_states_are_explicit_and_conservative(self):
        self.assertEqual(
            registry.AVAILABILITY_STATES,
            {"unknown", "available", "busy", "offline", "degraded", "restricted"},
        )
        self.assertEqual(registry.VERSION, "greenco-ai-registry/0.1.0")

    def test_presence_heartbeat_survives_optional_activity_provider_failure(self):
        class OneShotStop:
            def __init__(self):
                self.waited = False

            def is_set(self):
                return self.waited

            def wait(self, timeout):
                self.waited = True
                return True

        class ImmediateThread:
            def __init__(self, *, target, name, daemon):
                self.target = target

            def start(self):
                self.target()

        def failing_activity_provider():
            raise RuntimeError("temporary work-order lookup failure")

        with patch.object(registry, "record_heartbeat") as record:
            with patch.object(registry.threading, "Thread", ImmediateThread):
                registry.start_presence_heartbeat(
                    "test-ai",
                    service_id="test-service",
                    current_location="test module",
                    activity_provider=failing_activity_provider,
                    stop_event=OneShotStop(),
                )

        record.assert_called_once()
        presence = record.call_args.kwargs["presence"]
        self.assertEqual(presence["availability"], "degraded")
        self.assertEqual(presence["active_work_order_id"], "unknown")
        self.assertIn("activity lookup unavailable", presence["current_activity"])
        self.assertEqual(presence["service_id"], "test-service")


if __name__ == "__main__":
    unittest.main()
