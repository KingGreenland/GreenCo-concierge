import unittest
from unittest.mock import patch

import librarian_orchestrator as librarian


class LibrarianOrchestratorTests(unittest.TestCase):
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
        self.assertFalse(item["requires_approval"])
        self.assertEqual(item["payload"]["operation"], "orchestrate_request")
        self.assertIn("knowledge_matrix_index", item["required_capabilities"])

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
    @patch.object(librarian, "submit_request", side_effect=RuntimeError("database offline"))
    def test_gap_queue_outage_does_not_break_existing_task(self, submit, draw):
        draw.return_value = {
            "result_count": 0, "results": [], "retrieval_mode": "no_matches",
            "retrieval_diagnostics": {"local_succeeded": True},
        }
        result = librarian.draw_for_task(
            "greenco-conversation-ai", "dialogue state management"
        )
        self.assertEqual(result["knowledge_state"], "gap_queue_unavailable")
        self.assertEqual(result["gap_queue_error_code"], "RuntimeError")
        self.assertIsNone(result["gap_request"])
        submit.assert_called_once()

    @patch.object(librarian, "get_agent_knowledge")
    @patch.object(librarian, "submit_request")
    def test_retrieval_outage_does_not_create_false_research_gap(self, submit, draw):
        draw.return_value = {
            "result_count": 0, "results": [], "retrieval_mode": "unavailable",
            "retrieval_diagnostics": {
                "postgres_error_code": "OperationalError",
                "local_error_code": "OSError",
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

    @patch.object(librarian, "get_agent_knowledge")
    @patch.object(librarian.operational_log, "record_event")
    def test_draw_records_agent_and_librarian_operating_events(self, record, draw):
        draw.return_value = {
            "result_count": 1, "results": [{"title": "Reference"}],
            "retrieval_mode": "postgres_full_text",
        }
        result = librarian.draw_for_task(
            "greenco-conversation-ai", "test knowledge retrieval", queue_gaps=False
        )
        self.assertEqual(result["knowledge_state"], "drawn")
        systems = [call.args[0] for call in record.call_args_list]
        event_types = [call.args[1] for call in record.call_args_list]
        self.assertIn("greenco-conversation-ai", systems)
        self.assertIn("greenco-librarian", systems)
        self.assertIn("librarian.knowledge_draw", event_types)
        self.assertIn("librarian.knowledge_draw_served", event_types)

    def test_completion_check_does_not_claim_business_task_completion(self):
        with patch.object(librarian, "draw_for_task", return_value={
            "result_count": 1, "retrieval_mode": "postgres_full_text",
            "results": [{"title": "Guide", "source": "https://example.org", "source_id": "s", "chunk_id": "c"}],
            "gap_request": None,
        }):
            result = librarian.complete_task_knowledge_check("greenco-master-concierge", "task")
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



    @patch.object(librarian.matrix, "register_source")
    @patch("scripts.seed_us_business_knowledge.fetch_page")
    def test_research_candidate_registers_pending_link_only_without_ingestion(self, fetch_page, register):
        source = {"source_id": "candidate-1", "review_status": "pending", "license_status": "link_only"}
        register.return_value = source
        url = "https://www.sba.gov/counseling/plan-your-business/"
        result = librarian.research_candidate(url=url)
        self.assertEqual(result["status"], "awaiting_review")
        self.assertFalse(result["auto_ingested"])
        self.assertFalse(result["auto_approved"])
        self.assertFalse(result["fetch_performed"])
        self.assertFalse(result["content_stored"])
        self.assertIsNone(result["content_excerpt"])
        fetch_page.assert_not_called()
        self.assertEqual(result["review_status"], "pending")
        kwargs = register.call_args.kwargs
        self.assertEqual(kwargs["review_status"], "pending")
        self.assertEqual(kwargs["license_status"], "link_only")
        self.assertEqual(kwargs["authority_level"], "official_guidance")

    def test_research_candidate_rejects_unlisted_external_urls(self):
        with self.assertRaises(librarian.LibrarianRequestError):
            librarian.research_candidate(url="https://example.com/guide")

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
            "status": "awaiting_review", "source_id": "candidate-2",
            "auto_ingested": False, "auto_approved": False,
        }
        adapter = librarian.build_worker_adapter()
        result = adapter({
            "work_order_id": "work-2",
            "payload": {"operation": "research_candidate",
                        "url": "https://www.irs.gov/businesses/small-businesses-self-employed"},
        })
        self.assertTrue(result["verified"])
        self.assertEqual(result["completion_kind"], "librarian_source_candidate_registered")
        self.assertFalse(result["result"]["auto_ingested"])

if __name__ == "__main__":
    unittest.main()
