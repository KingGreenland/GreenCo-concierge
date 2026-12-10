import unittest
from unittest.mock import patch

import greenco_agent_knowledge
import greenco_knowledge_matrix
import internal_test_access
from greenco_agent_tester import SERVICE_TESTER_PROFILES


class SharedAgentKnowledgeGateTests(unittest.TestCase):
    def test_every_clone_agent_facade_exposes_bounded_knowledge_access(self):
        with patch("greenco_agent_knowledge.draw_for_agent", return_value={
            "knowledge_state": "available", "result_count": 1, "results": [],
            "authority": "reference_only",
        }) as draw, patch("greenco_agent_knowledge.propose_knowledge_for_agent", return_value={
            "status": "pending_review", "proposal_id": "proposal-1", "published": False,
        }) as propose, patch("greenco_agent_knowledge.list_knowledge_proposals_for_agent", return_value={
            "status": "available", "proposals": [], "review_scope": "own",
        }) as list_proposals:
            for ai_id in SERVICE_TESTER_PROFILES:
                with self.subTest(ai_id=ai_id):
                    facade = internal_test_access.create_agent_access(ai_id)
                    capabilities = facade.knowledge_capabilities()
                    self.assertTrue(capabilities["registered_clone_agent"])
                    self.assertEqual(capabilities["mode"], "pending_review_proposal_only")
                    self.assertFalse(capabilities["publishing_allowed"])
                    self.assertFalse(capabilities["direct_ingestion_allowed"])
                    self.assertTrue(capabilities["requires_owner_verified_database_identity"])
                    self.assertEqual(facade.draw_knowledge("plain-language writing")["authority"], "reference_only")
                    self.assertEqual(facade.propose_knowledge(
                        "Writing example", "A short original explanation.",
                        topic_keys=["writing_communication"],
                        source_refs=[{"kind": "internal", "label": "Clone-authored test"}],
                    )["status"], "pending_review")
                    self.assertEqual(facade.list_knowledge_proposals()["status"], "available")
            self.assertEqual(draw.call_count, len(SERVICE_TESTER_PROFILES))
            self.assertEqual(propose.call_count, len(SERVICE_TESTER_PROFILES))
            self.assertEqual(list_proposals.call_count, len(SERVICE_TESTER_PROFILES))
            for ai_id in SERVICE_TESTER_PROFILES:
                self.assertEqual(draw.call_args_list[list(SERVICE_TESTER_PROFILES).index(ai_id)].args[0], ai_id)

    @patch("database.database_writes_enabled", return_value=True)
    def test_all_clone_agents_can_propose_categories_without_activating_them(self, db_gate):
        with patch("greenco_knowledge_catalog.create_category", return_value={
            "slug": "language-tools", "status": "proposed",
        }) as create:
            for ai_id in SERVICE_TESTER_PROFILES:
                with self.subTest(ai_id=ai_id):
                    facade = internal_test_access.create_agent_access(ai_id)
                    result = facade.propose_knowledge_category(
                        "Language Tools", description="Proposed language reference section."
                    )
                    self.assertEqual(result["status"], "proposed")
            self.assertEqual(create.call_count, len(SERVICE_TESTER_PROFILES))
            self.assertTrue(all(call.kwargs["approve"] is False for call in create.call_args_list))

    @patch("database.database_writes_enabled", return_value=True)
    def test_only_librarian_facade_exposes_owner_approved_category_lifecycle(self, db_gate):
        coder = internal_test_access.create_agent_access("greenco-fix-coding-ai")
        self.assertEqual(coder.activate_knowledge_category(
            "Language Tools", approved_by="owner",
            approval_ref="00000000-0000-4000-8000-000000000001",
        )["reason"], "librarian_role_required")
        self.assertEqual(coder.retire_knowledge_category(
            "language-tools", approved_by="owner",
            approval_ref="00000000-0000-4000-8000-000000000001",
        )["reason"], "librarian_role_required")
        librarian = internal_test_access.create_agent_access("greenco-librarian")
        with patch("greenco_knowledge_catalog.create_category", return_value={
            "slug": "language-tools", "status": "active",
        }) as create, patch("greenco_knowledge_catalog.retire_category", return_value={
            "slug": "language-tools", "status": "retired", "physical_delete": False,
        }) as retire:
            activated = librarian.activate_knowledge_category(
                "Language Tools", approved_by="owner",
                approval_ref="00000000-0000-4000-8000-000000000001",
            )
            retired = librarian.retire_knowledge_category(
                "language-tools", approved_by="owner",
                approval_ref="00000000-0000-4000-8000-000000000001",
            )
        self.assertEqual(activated["status"], "active")
        self.assertEqual(create.call_args.kwargs["approve"], True)
        self.assertEqual(create.call_args.kwargs["approval_ref"], "00000000-0000-4000-8000-000000000001")
        self.assertEqual(retired["status"], "retired")
        self.assertFalse(retired["physical_delete"])
        retire.assert_called_once()

    @patch.dict("os.environ", {
        "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
        "GREENCO_CLONE_MATRIX_ENABLED": "true",
        "GREENCO_CLONE_MATRIX_ISOLATED": "false",
    })
    @patch("greenco_knowledge_matrix.submit_knowledge_proposal")
    def test_knowledge_proposal_write_stays_closed_without_both_matrix_gates(self, submit):
        result = greenco_agent_knowledge.propose_knowledge_for_agent(
            "greenco-program-creation-ai", "Draft", "Original text.",
            topic_keys=["writing_communication"],
            source_refs=[{"kind": "internal", "label": "test"}],
        )
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["reason"], "clone_matrix_gate_closed")
        self.assertFalse(result["published"])
        submit.assert_not_called()

    @patch.dict("os.environ", {
        "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
        "GREENCO_CLONE_MATRIX_ENABLED": "true",
        "GREENCO_CLONE_MATRIX_ISOLATED": "false",
    })
    @patch("greenco_knowledge_client.retrieve_for_agent")
    @patch("greenco_knowledge_retrieval.search", return_value=[{
        "title": "English Language Foundation",
        "source": "knowledge/developer/english-language-foundation.md",
    }])
    def test_enabled_matrix_flag_alone_uses_local_reference_not_matrix(self, local_search, retrieve):
        result = greenco_agent_knowledge.draw_for_agent(
            "greenco-program-creation-ai", "Design a modular application"
        )
        self.assertEqual(result["knowledge_state"], "available")
        self.assertEqual(result["retrieval_mode"], "bundled_local_reference")
        self.assertEqual(result["knowledge_write_state"]["status"], "blocked")
        local_search.assert_called_once()
        retrieve.assert_not_called()

    @patch.dict("os.environ", {
        "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
        "GREENCO_CLONE_MATRIX_ENABLED": "true",
        "GREENCO_CLONE_MATRIX_ISOLATED": "true",
    })
    @patch("database.database_writes_enabled", return_value=False)
    @patch("greenco_knowledge_matrix.submit_knowledge_proposal")
    def test_proposal_write_stays_closed_without_verified_database_identity(self, submit, db_gate):
        result = greenco_agent_knowledge.propose_knowledge_for_agent(
            "greenco-program-creation-ai", "Draft", "Original text.",
            topic_keys=["writing_communication"],
            source_refs=[{"kind": "internal", "label": "test"}],
        )
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["reason"], "clone_database_isolation_not_verified")
        submit.assert_not_called()

    @patch.dict("os.environ", {
        "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
        "GREENCO_CLONE_MATRIX_ENABLED": "true",
        "GREENCO_CLONE_MATRIX_ISOLATED": "true",
    })
    @patch("database.database_writes_enabled", return_value=True)
    @patch("greenco_knowledge_matrix.submit_knowledge_proposal", return_value={
        "status": "pending_review", "proposal_id": "proposal-2", "published": False,
        "ingested": False, "requires_librarian_review": True,
    })
    def test_approved_clone_gates_allow_only_a_pending_review_proposal(self, submit, db_gate):
        result = greenco_agent_knowledge.propose_knowledge_for_agent(
            "greenco-program-creation-ai", "Draft", "Original text.",
            topic_keys=["writing_communication"],
            source_refs=[{"kind": "internal", "label": "test"}],
        )
        self.assertEqual(result["status"], "pending_review")
        self.assertFalse(result["published"])
        self.assertFalse(result["ingested"])
        self.assertTrue(result["requires_librarian_review"])
        submit.assert_called_once()

    @patch.dict("os.environ", {
        "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
        "GREENCO_CLONE_MATRIX_ENABLED": "true",
        "GREENCO_CLONE_MATRIX_ISOLATED": "true",
    })
    @patch("database.database_writes_enabled", return_value=True)
    def test_master_identity_cannot_submit_a_knowledge_proposal(self, db_gate):
        result = greenco_agent_knowledge.propose_knowledge_for_agent(
            "greenco-master-control", "Draft", "Original text.",
            topic_keys=["writing_communication"],
            source_refs=[{"kind": "internal", "label": "test"}],
        )
        self.assertEqual(result["status"], "unavailable")
        self.assertEqual(result["error_code"], "KnowledgeMatrixError")
        self.assertFalse(result["published"])

    @patch.dict("os.environ", {
        "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
        "GREENCO_CLONE_MATRIX_ENABLED": "false",
        "GREENCO_CLONE_MATRIX_ISOLATED": "false",
    })
    @patch("greenco_knowledge_client.retrieve_for_agent")
    @patch("greenco_knowledge_retrieval.search", return_value=[{
        "title": "English Language Foundation",
        "source": "knowledge/developer/english-language-foundation.md",
    }])
    def test_clone_reads_bundled_reference_while_matrix_stays_closed(self, local_search, retrieve):
        result = greenco_agent_knowledge.draw_for_agent(
            "greenco-program-creation-ai", "Design a modular application"
        )
        self.assertEqual(result["knowledge_state"], "available")
        self.assertEqual(result["retrieval_mode"], "bundled_local_reference")
        self.assertEqual(result["matrix_state"], "not_verified_database_write_gate_closed")
        self.assertEqual(result["knowledge_write_state"]["status"], "blocked")
        local_search.assert_called_once()
        retrieve.assert_not_called()

    @patch.dict("os.environ", {
        "RENDER_SERVICE_ID": "srv-dc9j8jou01pc73a9sa10",
        "GREENCO_CLONE_MATRIX_ENABLED": "true",
        "GREENCO_CLONE_MATRIX_ISOLATED": "true",
    })
    @patch("database.matrix_read_only_enabled", return_value=True)
    @patch("greenco_knowledge_client.retrieve_for_agent", return_value={
        "ai_id": "greenco-program-creation-ai",
        "knowledge_state": "available",
        "results": [{"title": "Software architecture"}],
        "result_count": 1,
        "authority": "reference_only",
    })
    def test_enabled_clone_matrix_uses_shared_agent_identity_client(self, retrieve, matrix_reader):
        result = greenco_agent_knowledge.draw_for_agent(
            "greenco-program-creation-ai", "Design a modular application"
        )
        self.assertEqual(result["knowledge_state"], "available")
        self.assertEqual(result["ai_id"], "greenco-program-creation-ai")
        self.assertEqual(result["result_count"], 1)
        self.assertEqual(result["authority"], "reference_only")
        retrieve.assert_called_once_with(
            "greenco-program-creation-ai", "Design a modular application",
            limit=5, queue_gaps=False,
        )


if __name__ == "__main__":
    unittest.main()
