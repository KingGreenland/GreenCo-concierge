import unittest
from unittest.mock import patch

import greenco_evolution_handoff
import greenco_master_control


class MasterControlEvolutionDirectiveTests(unittest.TestCase):
    def _packet(self, observations):
        return greenco_evolution_handoff.build_handoff_packet(
            cycle_id="master-directive-test",
            summary={"source": "test"},
            observations=observations,
        )

    @patch("librarian_orchestrator.submit_request")
    @patch("coordinator_work_orders.enqueue_work_order")
    @patch("greenco_ai_registry.list_ais")
    def test_master_routes_diagnostics_and_knowledge_to_allowlisted_specialists(
        self, registry, enqueue, librarian
    ):
        registry.return_value = [
            {
                "ai_id": "greenco-fix-coding-ai",
                "capabilities": ["code_diagnostics", "code_repair_proposal"],
            }
        ]
        enqueue.return_value = {"work_order_id": "software-1", "status": "queued"}
        librarian.return_value = {"work_order_id": "knowledge-1", "status": "queued"}
        packet = self._packet([
            (
                "high", "ai_diagnostics", "Worker failure",
                "A registered worker reported a runtime error.",
                {"workers": [{
                    "worker_id": "worker-1", "last_error_code": "RuntimeError",
                    "state": "paused", "last_work_order_id": "order-1",
                }]},
            ),
            (
                "medium", "knowledge", "Coverage gap",
                "The agent lacks evidence for a required subject.",
                {"subject": "network administration"},
            ),
        ])

        result = greenco_master_control.review_evolution_handoff(packet)

        self.assertEqual(result["directives_issued"], 2)
        self.assertFalse(result["authority_granted"])
        self.assertFalse(result["source_edits_authorized"])
        self.assertFalse(result["execution_performed"])
        self.assertFalse(result["deployment_authorized"])
        self.assertEqual(enqueue.call_args.kwargs["domain"], "software")
        self.assertEqual(enqueue.call_args.kwargs["payload"]["operation"], "diagnose_and_propose_repair")
        self.assertEqual(librarian.call_args.kwargs["requested_by"], "greenco-master-control")
        self.assertEqual(librarian.call_args.kwargs["source"], "specialist_module")

    @patch("greenco_knowledge_client.context_for_module")
    def test_master_control_receives_shared_operational_knowledge(self, knowledge):
        expected = {
            "ai_id": "greenco-coordination-ai", "knowledge_state": "drawn",
            "retrieval_mode": "postgres_full_text", "results": [],
            "result_count": 0, "authority": "reference_only",
        }
        knowledge.return_value = expected
        with patch("greenco_ai_registry.list_ais", return_value=[]):
            result = greenco_master_control.review_evolution_handoff(self._packet([]))
        knowledge.assert_called_once()
        self.assertEqual(result["knowledge_context"], expected)

    @patch("librarian_orchestrator.submit_request")
    @patch("coordinator_work_orders.enqueue_work_order")
    @patch("greenco_ai_registry.list_ais")
    def test_master_reports_static_source_repair_proposals_without_applying_them(
        self, registry, enqueue, librarian
    ):
        registry.return_value = []
        packet = greenco_evolution_handoff.build_handoff_packet(
            cycle_id="source-review-directive",
            summary={
                "ai_evolution_campaign": {
                    "results": [{
                        "ai": {"ai_id": "greenco-conversation-ai"},
                        "source_review": {
                            "file_count": 1,
                            "files": [{
                                "path": "greenco_conversation_ai.py",
                                "fix_coding_review": {
                                    "status": "repair_recommended",
                                    "finding_count": 1,
                                    "repair_required": True,
                                    "findings": [{"code": "PYTHON_SYNTAX_ERROR", "severity": "high"}],
                                    "program_generation_handoff": {
                                        "requires_human_review": True,
                                        "execution_authorized": False,
                                        "deployment_authorized": False,
                                    },
                                },
                            }],
                        },
                    }],
                },
            },
            observations=[],
        )

        result = greenco_master_control.review_evolution_handoff(packet)

        source_summary = result["source_review_summary"]
        self.assertEqual(source_summary["agents_reviewed"], 1)
        self.assertEqual(source_summary["files_reviewed"], 1)
        self.assertEqual(source_summary["repair_proposals_pending_owner_review"], 1)
        self.assertTrue(source_summary["proposals"][0]["source_modified"] is False)
        self.assertFalse(source_summary["source_changes_authorized"])
        self.assertFalse(source_summary["execution_authorized"])
        self.assertFalse(source_summary["deployment_authorized"])
        enqueue.assert_not_called()
        librarian.assert_not_called()

    @patch("librarian_orchestrator.submit_request")
    @patch("coordinator_work_orders.enqueue_work_order")
    @patch("greenco_ai_registry.list_ais")
    def test_protected_findings_are_held_for_owner_review(
        self, registry, enqueue, librarian
    ):
        registry.return_value = []
        packet = self._packet([
            ("critical", "security", "Security boundary", "Review needed.", {}),
            ("high", "legal", "Legal applicability", "Jurisdiction check needed.", {}),
            ("high", "billing", "Payment controls", "Payment gate review needed.", {}),
        ])

        result = greenco_master_control.review_evolution_handoff(packet)

        self.assertEqual(result["directives_issued"], 0)
        self.assertEqual(len(result["owner_review"]), 3)
        enqueue.assert_not_called()
        librarian.assert_not_called()

    @patch("librarian_orchestrator.submit_request")
    @patch("coordinator_work_orders.enqueue_work_order")
    @patch("greenco_ai_registry.list_ais")
    def test_master_directive_batch_is_bounded_and_idempotent(
        self, registry, enqueue, librarian
    ):
        registry.return_value = []
        librarian.return_value = {"work_order_id": "same", "status": "queued"}
        packet = self._packet([
            ("medium", "knowledge", "Finding " + str(i), "Review the evidence.", {})
            for i in range(12)
        ])

        result = greenco_master_control.review_evolution_handoff(packet)

        self.assertEqual(result["directives_issued"], greenco_master_control.MAX_EVOLUTION_DIRECTIVES)
        self.assertEqual(librarian.call_count, greenco_master_control.MAX_EVOLUTION_DIRECTIVES)
        self.assertEqual(len({call.kwargs["idempotency_key"] for call in librarian.call_args_list}),
                         greenco_master_control.MAX_EVOLUTION_DIRECTIVES)
        enqueue.assert_not_called()


if __name__ == "__main__":
    unittest.main()
