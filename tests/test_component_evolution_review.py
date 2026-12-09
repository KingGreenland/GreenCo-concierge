import unittest

from component_evolution_review import (
    CONTROL_DOMAINS,
    EvolutionReviewError,
    build_research_queries,
    review_component,
)


class ComponentEvolutionReviewTests(unittest.TestCase):
    def setUp(self):
        self.profile = {
            "component_id": "demo.workflow",
            "name": "Workflow Engine",
            "purpose": "Create and track maintenance work orders",
            "current_version": "1.0.0",
            "current_metrics": {"security": 60},
        }
        self.evidence = [
            {
                "source_id": "nist-ssdf",
                "title": "NIST Secure Software Development Framework",
                "url": "https://csrc.nist.gov/pubs/sp/800/218/final",
                "publisher": "National Institute of Standards and Technology",
                "control": "security",
                "authority": "government_standard",
                "claim": "Use a risk-based secure software development lifecycle.",
                "published_at": "2022-02-03",
                "retrieved_at": "2026-12-08",
                "status": "final",
            },
            {
                "source_id": "owasp-samm",
                "title": "OWASP Software Assurance Maturity Model",
                "url": "https://owaspsamm.org/model/",
                "publisher": "OWASP Foundation",
                "control": "security",
                "authority": "recognized_standard",
                "claim": "Assess and improve software assurance across the lifecycle.",
                "published_at": "2026-07-06",
                "retrieved_at": "2026-12-08",
                "status": "final",
            },
        ]
        self.candidate = {
            "candidate_id": "security-controls-v2",
            "description": "Add threat modeling, dependency provenance, and security regression gates.",
            "control": "security",
            "expected_uplift": 35,
            "estimated_risk": 10,
            "compatible": True,
            "requires_new_program": False,
            "test_plan": ["unit tests", "security regression", "compatibility suite"],
            "rollback_plan": "Restore the prior versioned manifest and configuration.",
            "source_ids": ["nist-ssdf", "owasp-samm"],
        }

    def test_research_queries_cover_requested_component_controls(self):
        queries = build_research_queries("Workflow Engine", "maintenance workflow")
        self.assertGreaterEqual(len(queries), 8)
        self.assertTrue(any("security" in query for query in queries))
        self.assertTrue(all("official standard guidance" in query for query in queries))

    def test_research_and_evolution_can_propose_existing_program_upgrade(self):
        result = review_component(
            profile=self.profile,
            evidence=self.evidence,
            evolution_candidates=[self.candidate],
            as_of="2026-12-08",
            evolver_run_id="synthetic-evolver-run-1",
            evolver_completed=True,
        )
        self.assertEqual(result["decision"], "upgrade_existing")
        self.assertEqual(result["proposed_change"]["candidate_id"], "security-controls-v2")
        self.assertTrue(result["evolution_pass"]["second_pass_completed"])
        self.assertFalse(result["apply_performed"])
        self.assertFalse(result["source_code_written"])
        self.assertTrue(result["owner_review_required"])

    def test_component_research_is_queued_through_librarian_intake(self):
        from component_evolution_review import queue_librarian_research
        captured = {}
        def fake_submit_request(**kwargs):
            captured.update(kwargs)
            return {"work_order_id": "synthetic-librarian-order", "status": "queued"}
        result = queue_librarian_research(self.profile, fake_submit_request)
        self.assertEqual(result["librarian_request"]["status"], "queued")
        self.assertEqual(captured["source"], "specialist_module")
        self.assertFalse(result["search_performed"])
        self.assertFalse(result["evidence_verified"])
        self.assertIn("Workflow Engine", captured["subjects"])

    def test_research_ready_but_unverified_evolver_does_not_claim_completion(self):
        result = review_component(
            profile=self.profile, evidence=self.evidence,
            evolution_candidates=[self.candidate], as_of="2026-12-08",
        )
        self.assertEqual(result["decision"], "evolver_required")
        self.assertFalse(result["evolution_pass"]["second_pass_completed"])

    def test_ordered_workflow_calls_research_then_evolver(self):
        calls = []
        def research_adapter(request):
            calls.append(("research", request["component_id"]))
            return self.evidence
        def evolver_adapter(payload):
            calls.append(("evolver", payload["profile"]["component_id"]))
            return {
                "run_id": "synthetic-evolver-run-3",
                "completed": True,
                "candidates": [self.candidate],
            }
        from component_evolution_review import run_component_review
        result = run_component_review(
            profile=self.profile, research_adapter=research_adapter,
            evolver_adapter=evolver_adapter, as_of="2026-12-08",
        )
        self.assertEqual(calls, [("research", "demo.workflow"), ("evolver", "demo.workflow")])
        self.assertEqual(result["decision"], "upgrade_existing")
        self.assertTrue(result["workflow"]["evolver_completed"])
        self.assertFalse(result["apply_performed"])

    def test_unregistered_domain_cannot_claim_authority(self):
        bad = dict(self.evidence[0], url="https://trusted-looking-example.invalid/standard")
        with self.assertRaises(EvolutionReviewError):
            review_component(
                profile=self.profile, evidence=[bad],
                evolution_candidates=[], as_of="2026-12-08",
            )

    def test_publisher_must_match_registered_domain_owner(self):
        bad = dict(self.evidence[0], publisher="Fake Standards Office")
        with self.assertRaises(EvolutionReviewError):
            review_component(
                profile=self.profile, evidence=[bad],
                evolution_candidates=[], as_of="2026-12-08",
            )

    def test_publisher_cannot_claim_an_unapproved_authority_class(self):
        bad = dict(self.evidence[1], authority="government_standard")
        with self.assertRaises(EvolutionReviewError):
            review_component(
                profile=self.profile, evidence=[bad],
                evolution_candidates=[], as_of="2026-12-08",
            )

    def test_draft_and_superseded_sources_do_not_establish_current_standard(self):
        draft = [dict(item, status="draft") for item in self.evidence]
        result = review_component(
            profile=self.profile, evidence=draft,
            evolution_candidates=[self.candidate], as_of="2026-12-08",
        )
        self.assertEqual(result["decision"], "research_required")
        retired = [dict(item, status="superseded") for item in self.evidence]
        result = review_component(
            profile=self.profile, evidence=retired,
            evolution_candidates=[self.candidate], as_of="2026-12-08",
        )
        self.assertEqual(result["decision"], "research_required")

    def test_candidate_must_cite_existing_evidence_and_have_rollback(self):
        bad = dict(self.candidate, source_ids=["unknown-source"])
        with self.assertRaises(EvolutionReviewError):
            review_component(
                profile=self.profile, evidence=self.evidence,
                evolution_candidates=[bad], as_of="2026-12-08",
            )
        bad = dict(self.candidate, rollback_plan=" ")
        with self.assertRaises(EvolutionReviewError):
            review_component(
                profile=self.profile, evidence=self.evidence,
                evolution_candidates=[bad], as_of="2026-12-08",
            )

    def test_incompatible_improvement_requires_new_program_proposal(self):
        candidate = dict(self.candidate, compatible=False, requires_new_program=True)
        result = review_component(
            profile=self.profile, evidence=self.evidence,
            evolution_candidates=[candidate], as_of="2026-12-08",
            evolver_run_id="synthetic-evolver-run-2", evolver_completed=True,
        )
        self.assertEqual(result["decision"], "create_new_program")
        self.assertFalse(result["apply_performed"])


    def test_duplicate_evidence_ids_are_rejected_after_whitespace_normalization(self):
        duplicate = dict(self.evidence[0], source_id=" nist-ssdf ")
        with self.assertRaises(EvolutionReviewError):
            review_component(
                profile=self.profile, evidence=[self.evidence[0], duplicate],
                evolution_candidates=[], as_of="2026-12-08",
            )

    def test_candidate_rejects_unhashable_or_unknown_evidence_references(self):
        malformed = dict(self.candidate, source_ids=["nist-ssdf", []])
        with self.assertRaises(EvolutionReviewError):
            review_component(
                profile=self.profile, evidence=self.evidence,
                evolution_candidates=[malformed], as_of="2026-12-08",
            )

    def test_candidate_rejects_empty_test_steps(self):
        malformed = dict(self.candidate, test_plan=["unit tests", "  "])
        with self.assertRaises(EvolutionReviewError):
            review_component(
                profile=self.profile, evidence=self.evidence,
                evolution_candidates=[malformed], as_of="2026-12-08",
            )

    def test_duplicate_candidate_ids_are_rejected(self):
        duplicate = dict(self.candidate, description="A second proposal with the same ID.")
        with self.assertRaises(EvolutionReviewError):
            review_component(
                profile=self.profile, evidence=self.evidence,
                evolution_candidates=[self.candidate, duplicate],
                as_of="2026-12-08", evolver_run_id="synthetic-evolver-run-4",
                evolver_completed=True,
            )

    def test_research_insufficiency_prevents_evolver_invocation(self):
        calls = []
        def research_adapter(request):
            calls.append("research")
            return [self.evidence[0]]
        def evolver_adapter(payload):
            calls.append("evolver")
            return {
                "run_id": "should-not-run",
                "completed": True,
                "candidates": [self.candidate],
            }
        from component_evolution_review import run_component_review
        result = run_component_review(
            profile=self.profile, research_adapter=research_adapter,
            evolver_adapter=evolver_adapter, as_of="2026-12-08",
        )
        self.assertEqual(calls, ["research"])
        self.assertEqual(result["decision"], "research_required")
        self.assertFalse(result["workflow"]["evolver_invoked"])
        self.assertFalse(result["evolution_pass"]["second_pass_completed"])
        self.assertFalse(result["apply_performed"])

    def test_incomplete_evolver_receipt_fails_closed(self):
        from component_evolution_review import run_component_review
        def research_adapter(request):
            return self.evidence
        def evolver_adapter(payload):
            return {
                "run_id": "unfinished-run",
                "completed": False,
                "candidates": [self.candidate],
            }
        with self.assertRaises(EvolutionReviewError):
            run_component_review(
                profile=self.profile, research_adapter=research_adapter,
                evolver_adapter=evolver_adapter, as_of="2026-12-08",
            )

    def test_research_adapter_must_return_a_verified_evidence_list(self):
        from component_evolution_review import run_component_review
        with self.assertRaises(EvolutionReviewError):
            run_component_review(
                profile=self.profile, research_adapter=lambda request: {"status": "queued"},
                evolver_adapter=lambda payload: {},
                as_of="2026-12-08",
            )

    def test_candidate_references_are_normalized_before_review(self):
        candidate = dict(self.candidate, source_ids=[" nist-ssdf ", "owasp-samm"])
        result = review_component(
            profile=self.profile, evidence=self.evidence,
            evolution_candidates=[candidate], as_of="2026-12-08",
            evolver_run_id="synthetic-evolver-run-5", evolver_completed=True,
        )
        self.assertEqual(
            result["proposed_change"]["source_ids"],
            ["nist-ssdf", "owasp-samm"],
        )


    def test_baseline_requires_independent_evidence_for_each_profiled_control(self):
        profile = dict(
            self.profile,
            current_metrics={"security": 60, "reliability": 55},
        )
        result = review_component(
            profile=profile, evidence=self.evidence,
            evolution_candidates=[], as_of="2026-12-08",
        )
        self.assertEqual(result["decision"], "research_required")
        self.assertEqual(result["research"]["required_controls"], ["reliability", "security"])
        self.assertEqual(result["research"]["missing_controls"], ["reliability"])
        self.assertFalse(result["research"]["coverage_complete"])


    def test_candidate_must_cite_evidence_for_its_own_control(self):
        privacy_source = {
            "source_id": "w3c-privacy",
            "title": "W3C Privacy Principles",
            "url": "https://www.w3.org/TR/privacy-principles/",
            "publisher": "World Wide Web Consortium",
            "control": "privacy",
            "authority": "recognized_standard",
            "claim": "Apply privacy principles throughout system design.",
            "published_at": "2025-01-01",
            "retrieved_at": "2026-12-08",
            "status": "final",
        }
        candidate = dict(self.candidate, source_ids=["w3c-privacy"])
        with self.assertRaises(EvolutionReviewError):
            review_component(
                profile=self.profile, evidence=self.evidence + [privacy_source],
                evolution_candidates=[candidate], as_of="2026-12-08",
                evolver_run_id="synthetic-evolver-run-6", evolver_completed=True,
            )

    def test_empty_metrics_profile_reports_missing_baseline_coverage_consistently(self):
        profile = dict(self.profile, current_metrics={})
        result = review_component(
            profile=profile, evidence=[self.evidence[0]],
            evolution_candidates=[], as_of="2026-12-08",
        )
        self.assertFalse(result["research"]["coverage_complete"])
        self.assertEqual(result["research"]["missing_controls"], list(CONTROL_DOMAINS))


    def test_librarian_queue_requires_a_durable_request_receipt(self):
        from component_evolution_review import queue_librarian_research
        for receipt in ({}, {"status": "queued"}, {"work_order_id": "order-1", "status": "failed"}):
            with self.subTest(receipt=receipt):
                with self.assertRaises(EvolutionReviewError):
                    queue_librarian_research(
                        self.profile, lambda **kwargs: receipt,
                    )

    def test_librarian_queue_accepts_request_id_receipt(self):
        from component_evolution_review import queue_librarian_research
        result = queue_librarian_research(
            self.profile,
            lambda **kwargs: {"request_id": "request-7", "status": "accepted"},
        )
        self.assertEqual(result["librarian_request"]["request_id"], "request-7")
        self.assertFalse(result["search_performed"])
        self.assertFalse(result["evidence_verified"])


    def test_completed_evolver_with_no_candidates_retains_current_program(self):
        result = review_component(
            profile=self.profile, evidence=self.evidence,
            evolution_candidates=[], as_of="2026-12-08",
            evolver_run_id="synthetic-evolver-run-7", evolver_completed=True,
        )
        self.assertEqual(result["decision"], "retain_and_monitor")
        self.assertIsNone(result["proposed_change"])
        self.assertFalse(result["apply_performed"])
        self.assertTrue(result["owner_review_required"])

    def test_candidate_with_negative_benefit_risk_score_is_not_proposed(self):
        low_value = dict(self.candidate, expected_uplift=5, estimated_risk=20)
        result = review_component(
            profile=self.profile, evidence=self.evidence,
            evolution_candidates=[low_value], as_of="2026-12-08",
            evolver_run_id="synthetic-evolver-run-8", evolver_completed=True,
        )
        self.assertEqual(result["decision"], "retain_and_monitor")
        self.assertIsNone(result["proposed_change"])
        self.assertFalse(result["evolution_pass"]["ranked_candidates"][0]["eligible_for_proposal"])
        self.assertFalse(result["apply_performed"])


    def test_publication_age_does_not_make_a_recently_verified_standard_stale(self):
        result = review_component(
            profile=self.profile, evidence=self.evidence,
            evolution_candidates=[], as_of="2026-12-08",
        )
        nist = next(
            item for item in result["research"]["sources"]
            if item["source_id"] == "nist-ssdf"
        )
        self.assertGreater(nist["publication_age_days"], 365)
        self.assertEqual(nist["retrieval_age_days"], 0)
        self.assertEqual(nist["freshness_score"], 1.0)
        self.assertEqual(result["decision"], "evolver_required")

    def test_stale_retrievals_do_not_count_as_current_independent_evidence(self):
        stale = [
            dict(self.evidence[0], retrieved_at="2024-01-01"),
            dict(self.evidence[1], published_at="2023-01-01", retrieved_at="2024-01-01"),
        ]
        result = review_component(
            profile=self.profile, evidence=stale,
            evolution_candidates=[], as_of="2026-12-08",
        )
        self.assertEqual(result["decision"], "research_required")
        self.assertEqual(
            result["research"]["control_assessments"]["security"]["independent_publisher_domains"],
            0,
        )
        self.assertEqual(result["research"]["missing_controls"], ["security"])


if __name__ == "__main__":
    unittest.main()
