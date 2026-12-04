import unittest
from concierge_evolution_coordinator import assess_discrepancies, EvolutionRequestError

class ConciergeEvolutionCoordinatorTests(unittest.TestCase):
    def item(self, **updates):
        value = {"id":"CORE-1","class":"implementation_gap","stage":"specified","title":"Missing module","detail":"The approved requirement has no implementation.","impact":5,"urgency":4,"confidence":5,"effort":2}
        value.update(updates)
        return value

    def test_ranks_and_builds_specialist_work_package(self):
        result = assess_discrepancies({"items":[self.item()]})
        self.assertEqual(result["status"], "advisory_plan_only")
        self.assertEqual(result["ranked_discrepancies"][0]["id"], "CORE-1")
        self.assertEqual(result["work_packages"][0]["specialist"], "software_developer")
        self.assertFalse(result["controls"]["source_changes"])
        self.assertTrue(result["controls"]["human_approval_required"])

    def test_higher_priority_is_ranked_first(self):
        low = self.item(id="LOW", impact=1, urgency=1, confidence=1, effort=5)
        high = self.item(id="HIGH", impact=5, urgency=5, confidence=5, effort=1)
        result = assess_discrepancies({"items":[low, high]})
        self.assertEqual([x["id"] for x in result["ranked_discrepancies"]], ["HIGH","LOW"])

    def test_blocked_item_is_not_started(self):
        result = assess_discrepancies({"items":[self.item(stage="blocked")]})
        self.assertEqual(result["ranked_discrepancies"][0]["recommended_action"], "Record the blocker or approval needed; do not start implementation.")
        self.assertEqual(result["work_packages"][0]["status"], "proposed_not_assigned")

    def test_invalid_class_and_duplicate_ids_rejected(self):
        with self.assertRaises(EvolutionRequestError):
            assess_discrepancies({"items":[self.item(**{"class":"arbitrary"})]})
        with self.assertRaises(EvolutionRequestError):
            assess_discrepancies({"items":[self.item(),self.item()]})

    def test_video_gap_routes_to_joint_research_and_coding_cycle(self):
        result = assess_discrepancies({"items":[self.item(id="VIDEO-1", **{"class":"motion_realism_gap"})]})
        package = result["work_packages"][0]
        self.assertEqual(package["specialist"], "motion_researcher_and_renderer_engineer")
        self.assertIn("coding_ai_proposes_a_narrow_scoped_renderer_or_pipeline_upgrade_with_expected_benefit_effort_and_regression_risks", package["collaboration_sequence"])
        self.assertIn("media_qa_compares_blinded_before_after_frames_and_motion_sequences", package["collaboration_sequence"])
        self.assertIn("renderer_creates_two_independent_recreations_from_written_observations_without_copying_source_frames_or_creator_style", package["collaboration_sequence"])
        self.assertIn("media_qa_plays_reference_and_attempts_a_and_b_in_synchronized_side_by_side_view_and_records_comparative_ratings", package["collaboration_sequence"])
        sequence = package["collaboration_sequence"]
        self.assertIn("run_and_record_baseline_render_quality_time_per_frame_fps_memory_and_streaming_metrics", sequence)
        self.assertIn("diagnose_quality_motion_temporal_consistency_and_processing_bottlenecks_from_measured_evidence", sequence)
        self.assertIn("coding_ai_proposes_a_narrow_scoped_renderer_or_pipeline_upgrade_with_expected_benefit_effort_and_regression_risks", sequence)
        self.assertIn("render_same_scene_twice_with_independent_seeds_or_controlled_variations_and_preserve_both_outputs", sequence)
        self.assertIn("measure_candidate_quality_and_processing_time_against_previous_verified_baseline_using_repeated_fixed_input_runs", sequence)
        self.assertIn("retain_candidate_as_next_test_baseline_only_if_quality_gates_pass_and_speed_improves_or_has_a_documented_justified_tradeoff", sequence)
        self.assertIn("reject_and_restore_previous_test_baseline_if_quality_regresses_tests_fail_or_results_are_not_reproducible", sequence)
        self.assertIn("repeat_diagnose_upgrade_dual_recreation_and_measurement_cycle_from_new_verified_baseline_until_acceptance_criteria_or_iteration_limit", sequence)
        self.assertTrue(package["depends_on_human_approval"])

    def test_unbounded_or_boolean_scores_rejected(self):
        with self.assertRaises(EvolutionRequestError):
            assess_discrepancies({"items":[self.item(impact=True)]})
        with self.assertRaises(EvolutionRequestError):
            assess_discrepancies({"items":[self.item(urgency=9)]})

if __name__ == "__main__":
    unittest.main()
