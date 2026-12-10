import unittest
from contextlib import contextmanager
from datetime import datetime, timezone
from unittest.mock import patch

import greenco_language_intelligence as language


class MatrixLanguageRepositoryTests(unittest.TestCase):
    def _reader_connection(self, *, schema=True, registry_rows=None, audit_rows=None):
        registry_rows = registry_rows or []
        audit_rows = audit_rows or []

        class Cursor:
            def __init__(self, rows=None, row=None):
                self.rows = rows or []
                self.row = row

            def fetchone(self):
                return self.row

            def fetchall(self):
                return self.rows

        class Connection:
            def execute(self, sql, args=None):
                if "to_regclass('public.knowledge_language_registry')" in sql:
                    return Cursor(row={
                        "registry": "knowledge_language_registry" if schema else None,
                        "audit": "knowledge_language_audit" if schema else None,
                    })
                if "FROM knowledge_language_registry" in sql:
                    return Cursor(rows=registry_rows)
                if "FROM knowledge_language_audit" in sql:
                    return Cursor(rows=audit_rows)
                raise AssertionError("Unexpected reader query: " + sql)

        @contextmanager
        def connection():
            yield Connection()

        return connection

    def test_repository_requires_preprovisioned_tables(self):
        import database
        import greenco_knowledge_matrix as matrix
        with (
            patch.object(matrix, "require_matrix_reader"),
            patch.object(matrix, "ensure_schema"),
            patch.object(database, "matrix_reader_database_url", return_value="postgresql://reader"),
            patch.object(database, "matrix_reader_connection", side_effect=self._reader_connection(schema=False)),
        ):
            with self.assertRaisesRegex(language.LanguageServiceError, "runtime DDL is disabled"):
                language.MatrixLanguageRepository()

    def test_repository_loads_clone_packages_agents_rollouts_and_audit(self):
        import database
        import greenco_knowledge_matrix as matrix
        package = {
            "language_id": "en-us", "version": "1.0.0", "kind": "human",
            "display_name": "English", "specification": {"locale": "en-US"},
            "examples": [{"input": "x", "expected": "y"}],
            "conformance_tests": [{"name": "plain_language", "expected": "pass"}],
            "provenance": ["internal-guide"], "rights_status": "internal",
            "compatibility": {}, "state": "draft", "created_at": "2026-12-10T00:00:00+00:00",
            "approved_by": None, "content_hash": "a" * 64,
        }
        agent = {
            "agent_id": "greenco-librarian", "role": "Librarian",
            "required_capabilities": ["plain_language"], "installed": {},
        }
        rollout = {
            "greenco-librarian": {
                "state": "delivered", "installed_version": None,
                "competency_passed": None, "updated_at": "2026-12-10T00:00:00+00:00",
            }
        }
        reader = self._reader_connection(
            registry_rows=[
                {"record_type": "package", "record_key": "en-us@1.0.0", "payload": package, "content_hash": "a" * 64},
                {"record_type": "agent", "record_key": "greenco-librarian", "payload": agent,
                 "content_hash": language.MatrixLanguageRepository._digest(agent)},
                {"record_type": "rollout", "record_key": "en-us@1.0.0", "payload": rollout,
                 "content_hash": language.MatrixLanguageRepository._digest(rollout)},
            ],
            audit_rows=[{
                "occurred_at": datetime(2026, 12, 10, tzinfo=timezone.utc),
                "actor": "administrator", "action": "package_created",
                "record_ref": "en-us@1.0.0", "details": {"sha256": "a" * 64},
            }],
        )
        with (
            patch.object(matrix, "require_matrix_reader"),
            patch.object(matrix, "ensure_schema"),
            patch.object(database, "matrix_reader_database_url", return_value="postgresql://reader"),
            patch.object(database, "matrix_reader_connection", side_effect=reader),
        ):
            repo = language.MatrixLanguageRepository()
        self.assertIn(("en-us", "1.0.0"), repo.packages)
        self.assertIn("greenco-librarian", repo.agents)
        self.assertEqual(repo.rollouts["en-us@1.0.0"]["greenco-librarian"]["state"], "delivered")
        self.assertEqual(repo.audit[0]["action"], "package_created")

    def test_persist_uses_writer_for_registry_and_append_only_audit(self):
        import database
        import greenco_knowledge_matrix as matrix
        statements = []

        class Cursor:
            def fetchone(self):
                return {"registry": "knowledge_language_registry", "audit": "knowledge_language_audit"}

        class ReaderConnection:
            def execute(self, sql, args=None):
                return Cursor()

        class WriterConnection:
            def execute(self, sql, args=None):
                statements.append((sql, args))
                return Cursor()

        @contextmanager
        def reader():
            yield ReaderConnection()

        @contextmanager
        def writer():
            yield WriterConnection()

        with (
            patch.object(matrix, "require_matrix_reader"),
            patch.object(matrix, "require_matrix_writer"),
            patch.object(matrix, "ensure_schema"),
            patch.object(database, "matrix_reader_database_url", return_value="postgresql://reader"),
            patch.object(database, "matrix_reader_connection", side_effect=reader),
            patch.object(database, "matrix_writer_database_url", return_value="postgresql://writer"),
            patch.object(database, "matrix_writer_connection", side_effect=writer),
        ):
            repo = language.MatrixLanguageRepository(auto_persist=False)
            package = language.LanguagePackage(
                language_id="en-us", version="1.0.0", kind="human",
                display_name="English", specification={"locale": "en-US"},
                examples=[{"input": "x", "expected": "y"}],
                conformance_tests=[{"name": "plain_language", "expected": "pass"}],
                provenance=["internal-guide"], rights_status="internal",
                content_hash="a" * 64,
            )
            repo.packages[("en-us", "1.0.0")] = package
            repo.agents["greenco-librarian"] = language.Agent("greenco-librarian", "Librarian", [])
            repo.rollouts["en-us@1.0.0"] = {"greenco-librarian": {"state": "delivered"}}
            repo.audit.append({
                "at": "2026-12-10T00:00:00+00:00", "actor": "administrator",
                "action": "package_created", "ref": "en-us@1.0.0", "details": {},
            })
            repo.persist()
        sql = [item[0] for item in statements]
        self.assertEqual(sum("INSERT INTO knowledge_language_registry" in q for q in sql), 3)
        self.assertEqual(sum("INSERT INTO knowledge_language_audit" in q for q in sql), 1)
        self.assertFalse(any("CREATE TABLE" in q or "ALTER TABLE" in q for q in sql))

    def test_clone_agent_roster_registers_exactly_the_eleven_clone_agents(self):
        from greenco_agent_communication import CLONE_AGENT_IDS
        repository = language.InMemoryLanguageRepository()
        repository.clone_only = True
        service = language.LanguageService(repository)
        result = language.register_clone_agent_roster(service)
        self.assertEqual(result["registered_count"], 11)
        self.assertEqual(set(repository.agents), set(CLONE_AGENT_IDS))
        self.assertFalse(result["delivery_started"])

    def test_matrix_repository_rejects_package_version_content_conflict(self):
        import database
        import greenco_knowledge_matrix as matrix

        class Cursor:
            def fetchone(self):
                return None

        class ReaderConnection:
            def execute(self, sql, args=None):
                return type("ReaderCursor", (), {"fetchone": lambda self: {
                    "registry": "knowledge_language_registry", "audit": "knowledge_language_audit"
                }, "fetchall": lambda self: []})()

        class WriterConnection:
            def execute(self, sql, args=None):
                return Cursor()

        @contextmanager
        def reader():
            yield ReaderConnection()

        @contextmanager
        def writer():
            yield WriterConnection()

        with (
            patch.object(matrix, "require_matrix_reader"),
            patch.object(matrix, "require_matrix_writer"),
            patch.object(matrix, "ensure_schema"),
            patch.object(database, "matrix_reader_database_url", return_value="postgresql://reader"),
            patch.object(database, "matrix_reader_connection", side_effect=reader),
            patch.object(database, "matrix_writer_database_url", return_value="postgresql://writer"),
            patch.object(database, "matrix_writer_connection", side_effect=writer),
        ):
            repo = language.MatrixLanguageRepository(auto_persist=False)
            pkg = language.LanguagePackage(
                language_id="en-us", version="1.0.0", kind="human",
                display_name="English", specification={"locale": "en-US"},
                examples=[{"input": "x", "expected": "y"}],
                conformance_tests=[{"name": "plain_language", "expected": "pass"}],
                provenance=["internal-guide"], rights_status="internal",
                content_hash="a" * 64,
            )
            repo.packages[("en-us", "1.0.0")] = pkg
            with self.assertRaisesRegex(language.LanguageServiceError, "Immutable language package version"):
                repo.persist()

    def test_language_service_rejects_master_bound_agents(self):
        repository = language.InMemoryLanguageRepository()
        repository.clone_only = True
        service = language.LanguageService(repository)
        with self.assertRaisesRegex(language.LanguageServiceError, "eleven Clone-owned"):
            service.register_agent("greenco-master-control", role="Master Control")

    def test_authenticated_delivery_adapter_must_verify_receipt(self):
        class Adapter:
            def deliver(self, agent_id, package):
                return {"receipt_id": "receipt-123", "agent_id": agent_id}

            def verify_receipt(self, receipt, *, agent_id, language_id, version):
                return (
                    receipt.get("agent_id") == agent_id
                    and receipt.get("receipt_id") == "receipt-123"
                    and language_id == "en-us"
                    and version == "1.0.0"
                )

        service = language.LanguageService(
            language.InMemoryLanguageRepository(), delivery_adapter=Adapter()
        )
        service.register_agent("greenco-librarian", role="Librarian")
        service.create_package(
            language_id="en-us", version="1.0.0", kind="human",
            display_name="English", specification={"locale": "en-US"},
            examples=[{"input": "x", "expected": "y"}],
            conformance_tests=[{"name": "plain_language", "expected": "pass"}],
            provenance=["internal-guide"], rights_status="internal",
        )
        for state in ("research", "validation", "pending_approval"):
            service.advance_state("en-us", "1.0.0", state)
        service.advance_state(
            "en-us", "1.0.0", "released",
            evidence={
                "conformance_passed": True,
                "security_review_passed": True,
                "rights_review_passed": True,
            },
        )
        rollout = service.start_rollout("en-us", "1.0.0")
        item = rollout["agents"]["greenco-librarian"]
        self.assertTrue(rollout["delivery_adapter_configured"])
        self.assertEqual(item["state"], "delivered")
        self.assertEqual(item["delivery_status"], "delivered")
        self.assertEqual(item["delivery_receipt_id"], "receipt-123")

    def test_rollout_does_not_claim_delivery_without_authenticated_adapter(self):
        service = language.LanguageService(language.InMemoryLanguageRepository())
        service.register_agent("greenco-librarian", role="Librarian")
        service.create_package(
            language_id="en-us", version="1.0.0", kind="human",
            display_name="English", specification={"locale": "en-US"},
            examples=[{"input": "x", "expected": "y"}],
            conformance_tests=[{"name": "plain_language", "expected": "pass"}],
            provenance=["internal-guide"], rights_status="internal",
        )
        for state in ("research", "validation", "pending_approval"):
            service.advance_state("en-us", "1.0.0", state)
        service.advance_state(
            "en-us", "1.0.0", "released",
            evidence={
                "conformance_passed": True,
                "security_review_passed": True,
                "rights_review_passed": True,
            },
        )
        rollout = service.start_rollout("en-us", "1.0.0")
        self.assertEqual(rollout["pending_delivery_agents"], 1)
        self.assertFalse(rollout["delivery_adapter_configured"])
        self.assertEqual(rollout["agents"]["greenco-librarian"]["delivery_status"], "not_dispatched")
        with self.assertRaisesRegex(language.LanguageServiceError, "authenticated delivery receipt"):
            service.acknowledge("en-us", "1.0.0", "greenco-librarian", installed=True)

    def test_builtin_catalog_batches_durable_persistence_without_release_or_rollout(self):
        class DurableTestRepository(language.InMemoryLanguageRepository):
            def __init__(self):
                super().__init__()
                self.auto_persist = True
                self.persist_calls = 0

            def persist(self):
                self.persist_calls += 1

            def reload(self):
                return None

        repository = DurableTestRepository()
        service = language.LanguageService(repository)
        result = language.register_builtin_language_catalog(service)
        self.assertEqual(result["packages_seen"], 36)
        self.assertEqual(len(repository.packages), 36)
        self.assertEqual(repository.persist_calls, 1)
        self.assertEqual(result["released"], 0)
        self.assertEqual(result["rollouts_started"], 0)


if __name__ == "__main__":
    unittest.main()
