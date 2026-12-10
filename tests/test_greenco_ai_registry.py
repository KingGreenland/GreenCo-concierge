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

    def test_safe_error_code_distinguishes_missing_database_url(self):
        error = RuntimeError("DATABASE_URL is not configured")
        self.assertEqual(registry.safe_error_code(error), "database_url_missing")

    def test_safe_error_code_never_echoes_untrusted_exception_message(self):
        error = RuntimeError("password=must-never-be-logged")
        self.assertEqual(registry.safe_error_code(error), "registry_operation_failed")
        self.assertNotIn("must-never-be-logged", registry.safe_error_code(error))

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
        self.assertIn("greenco-concierge-evolution-test", ids)
        self.assertIn("greenco-master-control", ids)
        self.assertIn("greenco-coordination-ai", ids)
        self.assertIn("greenco-conversation-ai", ids)
        self.assertIn("greenco-program-evolution-ai", ids)
        self.assertIn("greenco-fix-coding-ai", ids)
        self.assertIn("greenco-program-creation-ai", ids)
        self.assertIn("greenco-filing-system-clone", ids)
        self.assertIn("greenco-creator-agent", ids)
        self.assertIn("greenco-video-evolution-ai", ids)
        self.assertEqual(len(registry.CORE_AI_COMPONENTS), 14)
        self.assertTrue(all(item["module_ref"] for item in registry.CORE_AI_COMPONENTS))

    def test_librarian_registry_includes_matrix_archive_rights_and_retention_capabilities(self):
        librarian = next(
            item for item in registry.CORE_AI_COMPONENTS
            if item["ai_id"] == "greenco-filing-system-clone"
        )
        for capability in (
            "matrix_archive_storage", "matrix_archive_retrieval",
            "matrix_storage_metrics", "customer_asset_rights_lookup",
            "knowledge_retention_preview", "knowledge_duplicate_review",
            "knowledge_source_provenance",
        ):
            with self.subTest(capability=capability):
                self.assertIn(capability, librarian["capabilities"])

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


if __name__ == "__main__":
    unittest.main()
