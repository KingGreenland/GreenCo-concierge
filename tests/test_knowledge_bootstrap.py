import os
import sys
import types
import unittest
import uuid
from contextlib import contextmanager
from unittest.mock import patch

import greenco_knowledge_bootstrap as bootstrap
import greenco_knowledge_matrix as matrix


class KnowledgeBootstrapTests(unittest.TestCase):
    def setUp(self):
        self.owner_env = patch.dict(os.environ, {
            "RENDER_SERVICE_ID": "",
            "GREENCO_CLONE_INTERNAL_MODE": "true",
            "GREENCO_CLONE_ID": matrix.greenco_runtime_identity.CLONE_CONCIERGE_ID,
            "GREENCO_MATRIX_OWNER": "clone",
            "GREENCO_CLONE_MATRIX_ISOLATED": "true",
        })
        self.owner_env.start()
        self.addCleanup(self.owner_env.stop)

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

    def test_bootstrap_is_disabled_outside_exact_test_service(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": matrix.greenco_runtime_identity.RENDER_MASTER_SERVICE_ID, "GREENCO_KNOWLEDGE_BOOTSTRAP": "true"}):
            self.assertIsNone(bootstrap.run_if_enabled())

    def test_bootstrap_requires_explicit_switch(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "", "GREENCO_CLONE_INTERNAL_MODE": "true", "GREENCO_CLONE_ID": matrix.greenco_runtime_identity.CLONE_CONCIERGE_ID, "GREENCO_MATRIX_OWNER": "clone",
            "GREENCO_CLONE_MATRIX_ISOLATED": "true", "GREENCO_KNOWLEDGE_BOOTSTRAP": "false"}):
            self.assertIsNone(bootstrap.run_if_enabled())

    def test_maintenance_loop_requires_test_service_and_explicit_switch(self):
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": matrix.greenco_runtime_identity.RENDER_MASTER_SERVICE_ID, "GREENCO_KNOWLEDGE_MAINTENANCE_ENABLED": "true"}):
            self.assertFalse(bootstrap.start_maintenance_loop())
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "", "GREENCO_CLONE_INTERNAL_MODE": "true", "GREENCO_CLONE_ID": matrix.greenco_runtime_identity.CLONE_CONCIERGE_ID, "GREENCO_MATRIX_OWNER": "clone",
            "GREENCO_CLONE_MATRIX_ISOLATED": "true", "GREENCO_KNOWLEDGE_MAINTENANCE_ENABLED": "false"}):
            self.assertFalse(bootstrap.start_maintenance_loop())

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
            database_url=lambda: "configured", ping=lambda: True, connection=fake_connection
        )
        fake_matrix = types.SimpleNamespace(
            TOPICS=topics,
            JURISDICTIONS=jurisdictions,
            ensure_schema=lambda: None,
            require_matrix_writer=lambda: None,
            is_matrix_owner_runtime=lambda: True,
            register_source=lambda **kwargs: {"source_id": str(uuid.uuid4())},
            index_local_library=lambda: {"errors": [], "documents_seen": 2, "documents_added": 2, "chunks_added": 4},
            matrix_status=lambda: {"database_schema": "initialized", "documents": 2},
            search=lambda query, limit=5, jurisdiction_code=None: [{"title": "test"}],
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
        with patch.dict(os.environ, {"RENDER_SERVICE_ID": "", "GREENCO_CLONE_INTERNAL_MODE": "true", "GREENCO_CLONE_ID": matrix.greenco_runtime_identity.CLONE_CONCIERGE_ID, "GREENCO_MATRIX_OWNER": "clone",
            "GREENCO_CLONE_MATRIX_ISOLATED": "true", "GREENCO_CLONE_MATRIX_ISOLATED": "true", "GREENCO_KNOWLEDGE_BOOTSTRAP": "true"}):
            with patch.dict(sys.modules, modules):
                result = bootstrap.run_if_enabled()
        self.assertTrue(result["schema_initialized"])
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
        from greenco_ai_knowledge_draw_points import AGENT_DRAW_POINTS
        from greenco_agent_communication import CLONE_AGENT_IDS
        expected_agents = len(CLONE_AGENT_IDS)
        self.assertEqual(result["agent_drawpoint_smoke"]["total"], expected_agents)
        self.assertEqual(result["agent_drawpoint_smoke"]["passed"], expected_agents)
        self.assertEqual(result["catalog_diagnostics"]["uncategorized_documents"], [])
        self.assertEqual(result["external_ingestion"], "not_enabled")



    def test_bootstrap_requires_clone_matrix_owner_flag(self):
        with patch.dict(os.environ, {
            "RENDER_SERVICE_ID": "",
            "GREENCO_CLONE_INTERNAL_MODE": "true",
            "GREENCO_CLONE_ID": matrix.greenco_runtime_identity.CLONE_CONCIERGE_ID,
            "GREENCO_MATRIX_OWNER": "read_only",
            "GREENCO_CLONE_MATRIX_ISOLATED": "true",
            "GREENCO_KNOWLEDGE_BOOTSTRAP": "true",
        }):
            self.assertIsNone(bootstrap.run_if_enabled())

    def test_agent_drawpoint_smoke_uses_only_clone_owned_roster(self):
        from greenco_agent_communication import CLONE_AGENT_IDS
        from greenco_ai_knowledge_draw_points import AGENT_DRAW_POINTS
        fake_drawpoints = types.SimpleNamespace(
            AGENT_DRAW_POINTS=AGENT_DRAW_POINTS,
            get_agent_knowledge=lambda ai_id, task, limit=3: {"result_count": 1, "retrieval_mode": "test"},
        )
        with patch.dict(sys.modules, {"greenco_ai_knowledge_draw_points": fake_drawpoints}):
            result = bootstrap.run_agent_drawpoint_smoke()
        self.assertEqual(result["total"], 11)
        self.assertEqual(result["passed"], 11)
        self.assertEqual({item["ai_id"] for item in result["agents"]}, set(CLONE_AGENT_IDS))
        self.assertFalse({"greenco-master-control", "greenco-coordination-ai"} & {item["ai_id"] for item in result["agents"]})

if __name__ == "__main__":
    unittest.main()
