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
        draw.return_value = {"result_count": 0, "results": [], "retrieval_mode": "no_results_or_unavailable"}
        submit.return_value = {"work_order_id": "abc", "status": "queued"}
        result = librarian.draw_for_task("greenco-conversation-ai", "dialogue state management")
        self.assertEqual(result["knowledge_state"], "research_gap_queued")
        submit.assert_called_once()
        self.assertEqual(submit.call_args.kwargs["subjects"], librarian.AGENT_DRAW_POINTS["greenco-conversation-ai"]["topics"])

    @patch.object(librarian, "get_agent_knowledge")
    @patch.object(librarian, "submit_request")
    def test_existing_knowledge_does_not_queue_duplicate_gap(self, submit, draw):
        draw.return_value = {"result_count": 2, "results": [{"title": "Guide"}], "retrieval_mode": "postgres_full_text"}
        result = librarian.draw_for_task("greenco-conversation-ai", "dialogue state management")
        self.assertEqual(result["knowledge_state"], "drawn")
        submit.assert_not_called()


    @patch.object(librarian, "get_agent_knowledge")
    @patch.object(librarian, "submit_request")
    def test_local_fallback_hit_still_queues_matrix_filing_gap(self, submit, draw):
        draw.return_value = {
            "result_count": 1, "results": [{"title": "Local guide"}],
            "retrieval_mode": "local_markdown_fallback",
        }
        submit.return_value = {"work_order_id": "gap-1", "status": "queued"}
        result = librarian.draw_for_task("greenco-conversation-ai", "dialogue state management")
        self.assertEqual(result["knowledge_state"], "fallback_unverified_gap_queued")
        self.assertFalse(result["matrix_verified"])
        submit.assert_called_once()

    @patch.object(librarian, "draw_for_task")
    def test_fallback_excerpt_does_not_pass_matrix_coverage_check(self, draw):
        draw.return_value = {
            "result_count": 1, "retrieval_mode": "local_markdown_fallback",
            "matrix_verified": False, "results": [{"title": "Local guide"}],
            "gap_request": {"work_order_id": "gap-1"},
        }
        result = librarian.complete_task_knowledge_check("greenco-master-concierge", "task")
        self.assertFalse(result["knowledge_check_passed"])
        self.assertFalse(result["matrix_verified"])


    def test_file_pending_agent_notes_stages_and_marks_outbox_receipt(self):
        import ai_workspace_manager
        note = {
            "note_id": "00000000-0000-4000-8000-000000000123",
            "ai_id": "greenco-librarian",
            "workspace_id": "00000000-0000-4000-8000-000000000456",
            "work_order_id": None, "note_type": "progress",
            "note_text": "Reviewed source provenance.", "evidence": {"sources": 2},
        }
        with (
            patch.object(ai_workspace_manager, "enabled", return_value=True),
            patch.object(ai_workspace_manager, "enqueue_existing_notes_for_librarian",
                         side_effect=[{"pending": 1}, {"pending": 0}]),
            patch.object(ai_workspace_manager, "list_pending_notes_for_librarian", return_value=[note]),
            patch.object(ai_workspace_manager, "mark_note_filed") as mark,
            patch.object(librarian.matrix, "stage_agent_note", return_value={
                "note_id": note["note_id"], "verified": True,
                "status": "pending_review", "searchable": False,
            }) as stage,
        ):
            result = librarian.file_pending_agent_notes()
        self.assertTrue(result["complete"])
        self.assertEqual(result["notes_staged"], 1)
        stage.assert_called_once()
        mark.assert_called_once_with(note["note_id"], status="filed")


    def test_file_pending_agent_notes_queues_continuation_for_remaining_batch(self):
        import ai_workspace_manager
        note = {
            "note_id": "00000000-0000-4000-8000-000000000125",
            "ai_id": "greenco-librarian",
            "workspace_id": "00000000-0000-4000-8000-000000000456",
            "work_order_id": None, "note_type": "progress",
            "note_text": "First bounded batch note.", "evidence": {},
        }
        next_note = {
            "note_id": "00000000-0000-4000-8000-000000000126",
        }
        with (
            patch.object(ai_workspace_manager, "enabled", return_value=True),
            patch.object(ai_workspace_manager, "enqueue_existing_notes_for_librarian",
                         side_effect=[{"pending": 501}, {"pending": 1}]),
            patch.object(ai_workspace_manager, "list_pending_notes_for_librarian",
                         side_effect=[[note], [next_note]]),
            patch.object(ai_workspace_manager, "mark_note_filed"),
            patch.object(librarian.matrix, "stage_agent_note", return_value={
                "note_id": note["note_id"], "verified": True,
                "status": "pending_review", "searchable": False,
            }),
            patch.object(librarian.coordinator_work_orders, "enqueue_work_order") as enqueue,
        ):
            result = librarian.file_pending_agent_notes()
        self.assertFalse(result["complete"])
        self.assertEqual(result["remaining_pending"], 1)
        self.assertTrue(result["continuation_queued"])
        self.assertEqual(enqueue.call_args.kwargs["idempotency_key"],
                         "librarian-agent-note-continuation:" + next_note["note_id"])
        self.assertEqual(enqueue.call_args.kwargs["payload"], {"operation": "file_agent_notes"})

    def test_file_pending_agent_notes_quarantines_secret_receipts(self):
        import ai_workspace_manager
        note = {
            "note_id": "00000000-0000-4000-8000-000000000124",
            "ai_id": "greenco-librarian",
            "workspace_id": "00000000-0000-4000-8000-000000000456",
            "work_order_id": None, "note_type": "observation",
            "note_text": "Potential credential", "evidence": {},
        }
        with (
            patch.object(ai_workspace_manager, "enabled", return_value=True),
            patch.object(ai_workspace_manager, "enqueue_existing_notes_for_librarian",
                         side_effect=[{"pending": 1}, {"pending": 0}]),
            patch.object(ai_workspace_manager, "list_pending_notes_for_librarian", return_value=[note]),
            patch.object(ai_workspace_manager, "mark_note_filed") as mark,
            patch.object(librarian.matrix, "stage_agent_note", return_value={
                "note_id": note["note_id"], "verified": True,
                "status": "quarantined", "searchable": False,
            }),
        ):
            result = librarian.file_pending_agent_notes()
        self.assertTrue(result["complete"])
        self.assertEqual(result["notes_quarantined"], 1)
        mark.assert_called_once_with(note["note_id"], status="quarantined")

    def test_unverified_matrix_receipt_keeps_note_in_retryable_outbox(self):
        import ai_workspace_manager
        note = {
            "note_id": "00000000-0000-4000-8000-000000000125",
            "ai_id": "greenco-librarian",
            "workspace_id": "00000000-0000-4000-8000-000000000456",
            "work_order_id": None, "note_type": "observation",
            "note_text": "Keep this note durable", "evidence": {},
        }
        with (
            patch.object(ai_workspace_manager, "enabled", return_value=True),
            patch.object(ai_workspace_manager, "enqueue_existing_notes_for_librarian",
                         side_effect=[{"pending": 1}, {"pending": 1}]),
            patch.object(ai_workspace_manager, "list_pending_notes_for_librarian", return_value=[note]),
            patch.object(ai_workspace_manager, "mark_note_filed") as mark,
            patch.object(librarian.matrix, "stage_agent_note", return_value={
                "note_id": note["note_id"], "verified": False,
                "status": "pending_review", "searchable": False,
            }),
        ):
            result = librarian.file_pending_agent_notes()
        self.assertFalse(result["complete"])
        self.assertEqual(result["remaining_pending"], 1)
        self.assertEqual(result["errors"][0]["error_code"], "LibrarianRequestError")
        self.assertEqual(mark.call_args.kwargs["status"], "retry")
        self.assertNotEqual(mark.call_args.kwargs["status"], "filed")

    def test_index_worker_cannot_pass_when_agent_note_outbox_is_incomplete(self):
        with (
            patch.object(librarian.matrix, "build_worker_adapter",
                         return_value=lambda job: {"verified": True, "result": {"complete": True}}),
            patch.object(librarian, "file_pending_agent_notes", return_value={
                "complete": False, "errors": [{"note_id": "x"}], "remaining_pending": 1,
            }),
        ):
            result = librarian.build_worker_adapter()({
                "work_order_id": "index-1", "payload": {"operation": "index_local_library"},
            })
        self.assertFalse(result["verified"])
        self.assertEqual(result["storage_state"], "incomplete")
        self.assertEqual(result["result"]["agent_notes"]["remaining_pending"], 1)

    def test_completion_draw_worker_does_not_verify_failed_matrix_coverage(self):
        with patch.object(librarian, "complete_task_knowledge_check", return_value={
            "knowledge_check_passed": False, "matrix_verified": False, "result_count": 1,
        }):
            result = librarian.build_worker_adapter()({
                "work_order_id": "draw-failed",
                "payload": {"operation": "completion_draw", "ai_id": "greenco-master-concierge", "task": "task"},
            })
        self.assertFalse(result["verified"])
        self.assertFalse(result["result"]["knowledge_check_passed"])
        self.assertEqual(result["completion_kind"], "task_knowledge_coverage_draw")

    def test_completion_draw_worker_verifies_only_matrix_backed_coverage(self):
        with patch.object(librarian, "complete_task_knowledge_check", return_value={
            "knowledge_check_passed": True, "matrix_verified": True, "result_count": 1,
        }):
            result = librarian.build_worker_adapter()({
                "work_order_id": "draw-passed",
                "payload": {"operation": "completion_draw", "ai_id": "greenco-master-concierge", "task": "task"},
            })
        self.assertTrue(result["verified"])
        self.assertTrue(result["result"]["knowledge_check_passed"])

    def test_completion_check_does_not_claim_business_task_completion(self):
        with patch.object(librarian, "draw_for_task", return_value={
            "result_count": 1, "retrieval_mode": "postgres_full_text", "matrix_verified": True,
            "results": [{"title": "Guide", "source": "https://example.org", "source_id": "s", "chunk_id": "c"}],
            "gap_request": None,
        }):
            result = librarian.complete_task_knowledge_check("greenco-master-concierge", "task")
        self.assertTrue(result["knowledge_check_passed"])
        self.assertIn("not proof of filing", result["note"].lower())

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
        self.assertFalse(result["knowledge_stored"])
        self.assertEqual(result["storage_state"], "pending_indexing")
        self.assertFalse(result["research_tasks"][0]["created"])
        self.assertEqual(result["index_work_order"]["work_order_id"], "index-1")
        self.assertEqual(enqueue.call_args.args, ())
        index_request = enqueue.call_args.kwargs
        self.assertEqual(index_request["domain"], "knowledge")
        self.assertEqual(index_request["payload"]["operation"], "index_local_library")
        self.assertEqual(index_request["payload"]["trigger_work_order_id"], "plan-1")
        self.assertEqual(index_request["idempotency_key"], "librarian-index:plan-1")


if __name__ == "__main__":
    unittest.main()
