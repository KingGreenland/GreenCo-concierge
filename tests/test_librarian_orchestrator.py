import unittest
from unittest.mock import patch

import librarian_orchestrator as librarian


class LibrarianOrchestratorTests(unittest.TestCase):
    def test_librarian_and_science_worker_have_separate_responsibilities(self):
        from greenco_ai_knowledge_draw_points import AGENT_DRAW_POINTS, draw_point_for
        matrix_topics = {key for key, _title in librarian.matrix.TOPICS}
        librarian_profile = AGENT_DRAW_POINTS["greenco-filing-system-clone"]
        scientist_profile = AGENT_DRAW_POINTS["greenco-knowledge-research-worker"]
        self.assertEqual(librarian_profile["name"], "GreenCo Clone Librarian")
        self.assertTrue(matrix_topics.issubset(set(librarian_profile["topics"])))
        self.assertEqual(scientist_profile["name"], "GreenCo Science Research Worker")
        self.assertIn("physics", scientist_profile["topics"])
        self.assertIn("critical_thinking", scientist_profile["topics"])
        self.assertNotIn("records_cataloging", scientist_profile["topics"])
        self.assertNotIn("database_information", scientist_profile["topics"])
        self.assertNotIn("software_engineering", scientist_profile["topics"])
        self.assertNotIn("writing_communication", scientist_profile["topics"])
        self.assertEqual(draw_point_for("greenco-filing-system-clone")["name"], "GreenCo Clone Librarian")

    def test_librarian_and_science_worker_are_separate_registered_roles(self):
        from greenco_ai_knowledge_draw_points import AGENT_DRAW_POINTS, draw_point_for
        matrix_topics = {key for key, _title in librarian.matrix.TOPICS}
        librarian_profile = AGENT_DRAW_POINTS["greenco-filing-system-clone"]
        scientist_profile = AGENT_DRAW_POINTS["greenco-knowledge-research-worker"]
        self.assertEqual(librarian_profile["name"], "GreenCo Clone Librarian")
        self.assertEqual(set(librarian_profile["topics"]), matrix_topics)
        self.assertEqual(scientist_profile["name"], "GreenCo Science Research Worker")
        self.assertIn("physics", scientist_profile["topics"])
        self.assertIn("critical_thinking", scientist_profile["topics"])
        self.assertNotIn("records_cataloging", scientist_profile["topics"])
        self.assertNotIn("database_information", scientist_profile["topics"])
        self.assertNotIn("software_engineering", scientist_profile["topics"])
        self.assertNotIn("writing_communication", scientist_profile["topics"])
        self.assertEqual(draw_point_for("greenco-filing-system-clone")["name"], "GreenCo Clone Librarian")

    def test_subjects_are_normalized_and_deduplicated(self):
        self.assertEqual(
            librarian.normalize_subjects([" Language ", "language", "Conversation"]),
            ["Language", "Conversation"],
        )

    def test_subject_limit_and_empty_subject_are_rejected(self):
        with self.assertRaises(librarian.LibrarianRequestError):
            librarian.normalize_subjects([])
        with self.assertRaises(librarian.LibrarianRequestError):
            librarian.normalize_subjects([" "])
        with self.assertRaises(librarian.LibrarianRequestError):
            librarian.normalize_subjects(["subject"] * 41)

    @patch.object(librarian.coordinator_work_orders, "enqueue_work_order")
    def test_submit_request_queues_bounded_knowledge_work(self, enqueue):
        enqueue.return_value = {"work_order_id": "abc", "status": "queued"}
        result = librarian.submit_request(
            objective="Build conversation programming knowledge",
            subjects=["language", "dialogue systems"],
        )
        self.assertEqual(result["status"], "queued")
        item = enqueue.call_args.kwargs
        self.assertEqual(item["domain"], "knowledge")
        self.assertEqual(item["source"], "clone_concierge")
        self.assertEqual(item["payload"]["requested_by"], "clone_concierge")
        self.assertFalse(item["requires_approval"])
        self.assertEqual(item["payload"]["operation"], "orchestrate_request")
        self.assertIn("filing_catalog_index", item["required_capabilities"])
        self.assertIn("knowledge_section_management", item["required_capabilities"])
        self.assertIn("knowledge_duplicate_review", item["required_capabilities"])
        self.assertIn("knowledge_agent_access", item["required_capabilities"])

    @patch.object(librarian, "get_agent_knowledge")
    @patch.object(librarian, "submit_request")
    def test_empty_draw_automatically_queues_gap(self, submit, draw):
        draw.return_value = {"result_count": 0, "results": [], "retrieval_mode": "no_matches"}
        submit.return_value = {"work_order_id": "abc", "status": "queued"}
        result = librarian.draw_for_task("greenco-conversation-ai", "dialogue state management")
        self.assertEqual(result["knowledge_state"], "research_gap_queued")
        submit.assert_called_once()
        self.assertEqual(submit.call_args.kwargs["subjects"], librarian.AGENT_DRAW_POINTS["greenco-conversation-ai"]["topics"])

    @patch.object(librarian, "get_agent_knowledge")
    @patch.object(librarian, "submit_request")
    def test_closed_matrix_gate_does_not_create_false_research_gap(self, submit, draw):
        draw.return_value = {
            "result_count": 0, "results": [],
            "retrieval_mode": "matrix_access_not_verified",
        }
        result = librarian.draw_for_task(
            "greenco-conversation-ai", "dialogue state management"
        )
        self.assertEqual(result["knowledge_state"], "retrieval_unavailable")
        self.assertIsNone(result["gap_request"])
        submit.assert_not_called()

    @patch.object(librarian, "get_agent_knowledge")
    @patch.object(librarian, "submit_request")
    def test_retrieval_outage_does_not_create_false_research_gap(self, submit, draw):
        draw.return_value = {
            "result_count": 0, "results": [], "retrieval_mode": "unavailable",
            "retrieval_diagnostics": {
                "postgres_error_code": "OperationalError",
                "filesystem_fallback": "disabled_database_is_source_of_truth",
            },
        }
        result = librarian.draw_for_task("greenco-conversation-ai", "dialogue state management")
        self.assertEqual(result["knowledge_state"], "retrieval_unavailable")
        self.assertIsNone(result["gap_request"])
        self.assertEqual(result["retrieval_diagnostics"]["postgres_error_code"], "OperationalError")
        submit.assert_not_called()

    @patch.object(librarian, "get_agent_knowledge")
    @patch.object(librarian, "submit_request")
    def test_existing_knowledge_does_not_queue_duplicate_gap(self, submit, draw):
        draw.return_value = {"result_count": 2, "results": [{"title": "Guide"}], "retrieval_mode": "postgres_full_text"}
        result = librarian.draw_for_task("greenco-conversation-ai", "dialogue state management")
        self.assertEqual(result["knowledge_state"], "drawn")
        submit.assert_not_called()

    def test_completion_draw_defaults_to_clone_identity(self):
        with patch.object(librarian, "complete_task_knowledge_check", return_value={"knowledge_check_passed": True}) as check:
            adapter = librarian.build_worker_adapter()
            result = adapter({"work_order_id": "clone-draw", "payload": {"operation": "completion_draw", "task": "verify clone knowledge"}})
        self.assertTrue(result["verified"])
        check.assert_called_once_with("greenco-concierge-evolution-test", "verify clone knowledge", jurisdiction_code=None)

    def test_completion_check_does_not_claim_business_task_completion(self):
        with patch.object(librarian, "draw_for_task", return_value={
            "result_count": 1, "retrieval_mode": "postgres_full_text",
            "results": [{"title": "Guide", "source": "https://example.org", "source_id": "s", "chunk_id": "c"}],
            "gap_request": None,
        }):
            result = librarian.complete_task_knowledge_check("greenco-concierge-evolution-test", "task")
        self.assertTrue(result["knowledge_check_passed"])
        self.assertIn("not proof", result["note"])

    @patch.object(librarian.coordinator_work_orders, "enqueue_work_order")
    @patch.object(librarian.matrix, "create_or_get_research_task")
    @patch.object(librarian.matrix, "ensure_schema")
    def test_plan_request_uses_atomic_research_task_deduplication(self, ensure, create_or_get, enqueue):
        create_or_get.return_value = {
            "task": {"task_id": "task-1", "status": "queued"},
            "created": False,
        }
        enqueue.return_value = {"work_order_id": "index-1", "status": "queued"}
        result = librarian.plan_request(
            {
                "operation": "orchestrate_request",
                "objective": "Build networking knowledge",
                "subjects": ["DNS", "IP routing"],
                "requested_by": "administrator",
                "jurisdiction_code": "US",
                "priority": 70,
            },
            work_order_id="plan-1",
        )
        self.assertEqual(create_or_get.call_count, 2)
        self.assertEqual(result["subjects_registered"], 2)
        self.assertFalse(result["research_tasks"][0]["created"])
        self.assertEqual(result["index_work_order"]["work_order_id"], "index-1")
        self.assertEqual(enqueue.call_args.args, ())
        index_request = enqueue.call_args.kwargs
        self.assertEqual(index_request["domain"], "knowledge")
        self.assertEqual(index_request["payload"]["operation"], "index_local_library")
        self.assertEqual(index_request["payload"]["trigger_work_order_id"], "plan-1")
        self.assertEqual(index_request["idempotency_key"], "librarian-index:plan-1")



    @patch("librarian_connection_checker.run_bounded_batch")
    def test_research_candidate_uses_checker_and_keeps_rights_review_pending(self, run_batch):
        run_batch.return_value = {
            "verified": True,
            "session": {"status": "closed"},
            "evidence_ref": "connection-checker-session:session-1",
            "results": [{
                "status": "registered_pending_review",
                "source_id": "candidate-1",
                "review_status": "pending",
                "quarantine_id": "quarantine-1",
            }],
        }
        url = "https://www.sba.gov/counseling/plan-your-business/"
        result = librarian.research_candidate(url=url)
        self.assertEqual(result["status"], "registered_pending_review")
        self.assertFalse(result["auto_ingested"])
        self.assertFalse(result["auto_approved"])
        self.assertTrue(result["rights_review_required"])
        self.assertTrue(result["gate_closed"])
        candidate = run_batch.call_args.kwargs["candidates"][0]
        self.assertEqual(candidate["license_status"], "link_only")
        self.assertIn("manifest allowlist", candidate["source_provenance"])

    def test_research_candidate_rejects_unlisted_external_urls(self):
        with self.assertRaises(librarian.LibrarianRequestError):
            librarian.research_candidate(url="https://example.com/guide")

    @patch("librarian_connection_checker.run_bounded_batch")
    def test_research_candidate_does_not_fetch_existing_matrix_source_again(self, run_batch):
        run_batch.return_value = {
            "verified": True, "session": None, "gate_opened": False,
            "results": [{
                "status": "already_in_matrix", "source_id": "stored-source",
                "review_status": "approved", "license_status": "internal",
                "document_id": "stored-document",
            }],
        }
        result = librarian.research_candidate(
            url="https://www.sba.gov/counseling/plan-your-business/"
        )
        self.assertEqual(result["status"], "already_in_matrix")
        self.assertEqual(result["source_id"], "stored-source")
        self.assertFalse(result["gate_closed"])
        run_batch.assert_called_once()

    @patch.object(librarian.coordinator_work_orders, "enqueue_work_order")
    def test_submit_research_candidate_queues_only_manifest_url(self, enqueue):
        enqueue.return_value = {"work_order_id": "research-1", "status": "queued"}
        url = "https://www.irs.gov/businesses/small-businesses-self-employed"
        result = librarian.submit_research_candidate(url=url)
        self.assertEqual(result["status"], "queued")
        order = enqueue.call_args.kwargs
        self.assertEqual(order["payload"]["operation"], "research_candidate")
        self.assertFalse(order["requires_approval"])
        with self.assertRaises(librarian.LibrarianRequestError):
            librarian.submit_research_candidate(url="https://example.com/guide")

    @patch.object(librarian, "research_candidate")
    def test_worker_research_candidate_returns_review_only_evidence(self, research):
        research.return_value = {
            "status": "registered_pending_review", "source_id": "candidate-2",
            "auto_ingested": False, "auto_approved": False,
        }
        adapter = librarian.build_worker_adapter()
        result = adapter({
            "work_order_id": "work-2",
            "payload": {"operation": "research_candidate",
                        "url": "https://www.irs.gov/businesses/small-businesses-self-employed"},
        })
        self.assertTrue(result["verified"])
        self.assertEqual(result["completion_kind"], "librarian_research_candidate")
        self.assertFalse(result["result"]["auto_ingested"])


    @patch.object(librarian.matrix, "index_local_library")
    @patch.object(librarian.coordinator_work_orders, "current_service_scope", return_value="clone")
    def test_worker_runs_local_library_index_in_clone_scope(self, scope, index):
        index.return_value = {
            "run_id": "run-123", "documents_seen": 9, "documents_added": 9,
            "chunks_added": 24, "errors": [],
        }
        result = librarian.build_worker_adapter()({
            "work_order_id": "index-123",
            "payload": {"operation": "index_local_library"},
        })
        self.assertTrue(result["verified"])
        self.assertEqual(result["completion_kind"], "librarian_library_index")
        self.assertEqual(result["evidence_ref"], "librarian-index:run-123")
        index.assert_called_once_with()
        scope.assert_called_once_with()

    @patch.object(librarian.matrix, "index_local_library")
    @patch.object(librarian.coordinator_work_orders, "current_service_scope", return_value="master")
    def test_worker_refuses_library_index_outside_clone_scope(self, scope, index):
        with self.assertRaises(librarian.LibrarianRequestError):
            librarian.build_worker_adapter()({
                "work_order_id": "index-denied",
                "payload": {"operation": "index_local_library"},
            })
        index.assert_not_called()

    @patch.object(librarian.matrix, "index_local_library")
    @patch.object(librarian.coordinator_work_orders, "current_service_scope", return_value="clone")
    def test_worker_reports_partial_index_without_false_success(self, scope, index):
        index.return_value = {
            "run_id": "run-partial", "documents_seen": 9, "documents_added": 8,
            "chunks_added": 21, "errors": [{"path": "bad.md", "error_code": "UnicodeError"}],
        }
        result = librarian.build_worker_adapter()({
            "work_order_id": "index-partial",
            "payload": {"operation": "index_local_library"},
        })
        self.assertFalse(result["verified"])
        self.assertEqual(result["completion_kind"], "librarian_library_index_partial")

if __name__ == "__main__":
    unittest.main()
