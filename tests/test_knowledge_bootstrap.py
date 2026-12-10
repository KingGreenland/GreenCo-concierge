import os
import sys
import types
import unittest
import uuid
from contextlib import contextmanager
from unittest.mock import Mock, patch

import greenco_knowledge_bootstrap as bootstrap
import greenco_knowledge_matrix as matrix


class KnowledgeBootstrapTests(unittest.TestCase):
    def test_external_source_manifest_is_metadata_only_and_rights_gated(self):
        sources = bootstrap.load_external_source_manifest()
        self.assertGreaterEqual(len(sources), 30)
        self.assertTrue(all(item["license_status"] == "link_only" for item in sources))
        self.assertTrue(all(item["review_status"] == "pending" for item in sources))
        self.assertTrue(all(item["metadata"]["content_stored"] is False for item in sources))
        self.assertTrue(all("content" not in item for item in sources))
        self.assertTrue(all(item["jurisdiction_code"] in {"GLOBAL", "US", "US-PA"} for item in sources))
        valid_topics = {key for key, _title in matrix.TOPICS}
        self.assertTrue(all(set(item["topics"]).issubset(valid_topics) for item in sources))

    def test_webster_historical_dictionary_is_link_only_and_rights_gated(self):
        sources = bootstrap.load_external_source_manifest()
        webster = [item for item in sources if item["version_label"].startswith("1913-Webster-Gutenberg-")]
        self.assertEqual(len(webster), 10)
        self.assertTrue(all(item["license_status"] == "link_only" for item in webster))
        self.assertTrue(all(item["review_status"] == "pending" for item in webster))
        self.assertTrue(all(item["metadata"]["content_stored"] is False for item in webster))
        self.assertTrue(all("content" not in item for item in webster))

    def test_bootstrap_is_disabled_outside_exact_test_service(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "production", "GREENCO_KNOWLEDGE_BOOTSTRAP": "true"}):
            self.assertIsNone(bootstrap.run_if_enabled())

    def test_bootstrap_requires_explicit_switch(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": bootstrap.TEST_SERVICE_ID, "GREENCO_KNOWLEDGE_BOOTSTRAP": "false"}):
            self.assertIsNone(bootstrap.run_if_enabled())

    def test_bootstrap_requires_explicit_matrix_access_gate(self):
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": bootstrap.TEST_SERVICE_ID,
            "GREENCO_KNOWLEDGE_BOOTSTRAP": "true",
            "GREENCO_CLONE_MATRIX_ISOLATED": "true",
            "GREENCO_CLONE_MATRIX_ENABLED": "false",
        }):
            result = bootstrap.run_if_enabled()
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["reason"], "clone_matrix_access_gate_disabled")

    def test_bootstrap_requires_explicit_matrix_enable_flag(self):
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": bootstrap.TEST_SERVICE_ID,
            "GREENCO_KNOWLEDGE_BOOTSTRAP": "true",
            "GREENCO_CLONE_MATRIX_ISOLATED": "true",
            "GREENCO_CLONE_MATRIX_ENABLED": "false",
        }):
            result = bootstrap.run_if_enabled()
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["reason"], "clone_matrix_access_gate_disabled")

    def test_maintenance_loop_requires_test_service_and_explicit_switch(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "production", "GREENCO_KNOWLEDGE_MAINTENANCE_ENABLED": "true"}):
            self.assertFalse(bootstrap.start_maintenance_loop())
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": bootstrap.TEST_SERVICE_ID, "GREENCO_KNOWLEDGE_MAINTENANCE_ENABLED": "false"}):
            self.assertFalse(bootstrap.start_maintenance_loop())

        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": bootstrap.TEST_SERVICE_ID,
            "GREENCO_KNOWLEDGE_MAINTENANCE_ENABLED": "true",
            "GREENCO_CLONE_MATRIX_ISOLATED": "true",
            "GREENCO_CLONE_MATRIX_ENABLED": "false",
        }):
            self.assertFalse(bootstrap.start_maintenance_loop())

    def test_research_worker_requires_explicit_matrix_enable_flag(self):
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": bootstrap.TEST_SERVICE_ID,
            "GREENCO_KNOWLEDGE_RESEARCH_WORKER_ENABLED": "true",
            "GREENCO_CLONE_MATRIX_ISOLATED": "true",
            "GREENCO_CLONE_MATRIX_ENABLED": "false",
        }, clear=True):
            result = bootstrap.start_research_worker_if_ready({
                "schema_initialized": True,
                "indexing": {"errors": []},
            })
        self.assertFalse(result["started"])
        self.assertEqual(result["reason"], "clone_matrix_access_gate_disabled")

    def test_research_task_queue_is_idempotent_for_existing_tasks(self):
        class ExistingCursor:
            def fetchone(self):
                return {"task_id": str(uuid.uuid4()), "status": "queued"}

        class ExistingConnection:
            def execute(self, *args, **kwargs):
                return ExistingCursor()

        @contextmanager
        def fake_connection():
            yield ExistingConnection()

        fake_database = types.SimpleNamespace(connection=fake_connection)
        with patch.dict(sys.modules, {"database": fake_database}), patch.object(matrix, "create_research_task") as create:
            result = bootstrap.register_subject_research_tasks(matrix)
        self.assertEqual(result["created"], 0)
        self.assertEqual(result["already_queued"], 21)
        self.assertEqual(result["status_counts"], {"queued": 21})
        self.assertEqual(create.call_count, 0)

    @patch.dict(os.environ, {
        "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
        "GREENCO_KNOWLEDGE_BOOTSTRAP": "true",
        "GREENCO_CLONE_MATRIX_ISOLATED": "true",
        "GREENCO_CLONE_MATRIX_ENABLED": "true",
    })
    @patch("database.database_writes_enabled", return_value=False)
    @patch("database.ping", side_effect=AssertionError("DB ping must not run before identity verification"))
    def test_bootstrap_stays_blocked_without_owner_verified_database_identity(self, ping, db_gate):
        result = bootstrap.run_if_enabled()
        self.assertEqual(result, {
            "status": "blocked", "reason": "clone_database_isolation_not_verified"
        })
        ping.assert_not_called()

    def test_invalid_volume_manifest_stops_before_schema_or_catalog_writes(self):
        fake_database = types.SimpleNamespace(database_url=lambda: "configured", ping=lambda: True, database_writes_enabled=lambda: True)
        fake_matrix = types.SimpleNamespace(
            validate_local_library_manifest=lambda: {"valid": False, "expected_volumes": 0, "paths": []},
            ensure_schema=Mock(),
        )
        fake_catalog = types.SimpleNamespace(ensure_schema=unittest.mock.Mock())
        modules = {
            "database": fake_database,
            "greenco_knowledge_matrix": fake_matrix,
            "greenco_knowledge_catalog": fake_catalog,
        }
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": bootstrap.TEST_SERVICE_ID,
            "GREENCO_KNOWLEDGE_BOOTSTRAP": "true",
            "GREENCO_CLONE_MATRIX_ISOLATED": "true",
            "GREENCO_CLONE_MATRIX_ENABLED": "true",
        }):
            with patch.dict(sys.modules, modules):
                with self.assertRaisesRegex(RuntimeError, "volume manifest validation failed"):
                    bootstrap.run_if_enabled()
        fake_matrix.ensure_schema.assert_not_called()
        fake_catalog.ensure_schema.assert_not_called()

    def test_bootstrap_runs_only_after_database_readiness(self):
        topics = sys.modules["greenco_knowledge_matrix"].TOPICS
        jurisdictions = sys.modules["greenco_knowledge_matrix"].JURISDICTIONS

        class FakeCursor:
            def fetchone(self):
                return None

            def fetchall(self):
                return []

        class FakeConnection:
            def execute(self, *args, **kwargs):
                return FakeCursor()

        @contextmanager
        def fake_connection():
            yield FakeConnection()

        database = types.SimpleNamespace(
            database_url=lambda: "configured", ping=lambda: True, database_writes_enabled=lambda: True, matrix_read_only_enabled=lambda: True, connection=fake_connection
        )
        def fake_search(query, limit=5, jurisdiction_code=None):
            from greenco_ai_knowledge_draw_points import LANGUAGE_FOUNDATION_QUERIES, LANGUAGE_FOUNDATION_TITLES
            if query in {item[1] for item in LANGUAGE_FOUNDATION_QUERIES}:
                return [{"title": title.replace("-", " ")} for title in sorted(LANGUAGE_FOUNDATION_TITLES)]
            expected = {query: title for title, query in bootstrap.VOLUME_RETRIEVAL_QUERIES}.get(query)
            if expected:
                return [{"title": expected}]
            return [{"title": "test"}]

        fake_matrix = types.SimpleNamespace(
            TOPICS=topics,
            JURISDICTIONS=jurisdictions,
            validate_local_library_manifest=lambda: {"valid": True, "expected_volumes": 22, "paths": ["knowledge/developer/english-language-foundation.md"]},
            ensure_schema=lambda: None,
            register_source=lambda **kwargs: {"source_id": str(uuid.uuid4())},
            index_local_library=lambda: {"errors": [], "documents_seen": 2, "documents_added": 2, "chunks_added": 4},
            matrix_status=lambda: {"database_schema": "initialized", "documents": 2},
            search=fake_search,
            create_research_task=lambda query, jurisdiction_code=None, requested_by="system", priority=50: {"task_id": "test-task", "status": "queued"},
        )
        catalog = types.SimpleNamespace(
            ensure_schema=lambda: None,
            maintenance_report=lambda limit=20: {"counts": {"files": 2}, "recent_events": []},
            search_catalog=lambda query, limit=5: [{"title": "test"}],
            catalog_tree=lambda: [{"slug": "domain", "children": [{"slug": "category"}]}],
        )
        modules = {
            "database": database,
            "greenco_knowledge_matrix": fake_matrix,
            "greenco_knowledge_catalog": catalog,
        }
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": bootstrap.TEST_SERVICE_ID, "GREENCO_KNOWLEDGE_BOOTSTRAP": "true", "GREENCO_CLONE_MATRIX_ISOLATED": "true", "GREENCO_CLONE_MATRIX_ENABLED": "true"}):
            with patch.dict(sys.modules, modules):
                result = bootstrap.run_if_enabled()
        self.assertTrue(result["schema_initialized"])
        self.assertEqual(result["volume_manifest"]["expected_volumes"], 22)

        self.assertEqual(result["matrix"]["documents"], 2)
        self.assertEqual(result["catalog"]["counts"]["files"], 2)
        self.assertEqual(result["taxonomy"]["domain_count"], 1)
        self.assertEqual(result["taxonomy"]["category_count"], 1)
        self.assertEqual(result["taxonomy"]["subcategory_count"], 0)
        self.assertEqual(result["retrieval_smoke"]["matrix_results"], 1)
        self.assertEqual(result["retrieval_smoke"]["catalog_results"], 1)
        self.assertEqual(result["external_source_metadata"]["sources_registered"], len(bootstrap.load_external_source_manifest()))
        self.assertEqual(result["external_source_metadata"]["errors"], [])
        self.assertEqual(result["research_task_queue"]["tasks_seen"], 21)
        self.assertEqual(result["research_task_queue"]["created"], 21)
        self.assertEqual(result["research_task_queue"]["status_counts"], {"queued": 21})
        self.assertEqual(result["research_task_queue"]["worker_status"], "not_deployed")
        self.assertEqual(result["research_task_queue"]["errors"], [])
        self.assertEqual(result["subject_retrieval_smoke"]["total"], 21)
        self.assertEqual(result["subject_retrieval_smoke"]["passed"], 21)
        self.assertEqual(result["volume_retrieval_smoke"]["total"], 22)
        self.assertEqual(result["volume_retrieval_smoke"]["passed"], 22)
        from greenco_ai_knowledge_draw_points import AGENT_DRAW_POINTS, draw_point_for
        from greenco_agent_tester import SERVICE_TESTER_PROFILES
        expected_agents = set(SERVICE_TESTER_PROFILES)
        self.assertEqual(len(expected_agents), 13)
        self.assertEqual(set(AGENT_DRAW_POINTS), expected_agents)
        valid_topics = {key for key, _title in matrix.TOPICS}
        for ai_id in AGENT_DRAW_POINTS:
            point = draw_point_for(ai_id)
            with self.subTest(ai_id=ai_id):
                self.assertTrue(point["topics"])
                self.assertIn("writing_communication", point["topics"])
                self.assertTrue(set(point["topics"]).issubset(valid_topics))
                self.assertTrue(point["starter_queries"])
        self.assertNotIn("greenco-master-control", AGENT_DRAW_POINTS)
        self.assertNotIn("greenco-coordination-ai", AGENT_DRAW_POINTS)
        self.assertEqual(result["agent_drawpoint_smoke"]["total"], len(expected_agents))
        self.assertEqual(result["agent_drawpoint_smoke"]["passed"], len(expected_agents))
        self.assertEqual(result["catalog_diagnostics"]["uncategorized_documents"], [])
        self.assertEqual(result["external_ingestion"], "not_enabled")


if __name__ == "__main__":
    unittest.main()
