import unittest

from video_evolution import (
    FEEDBACK_VERSION, build_video_feedback, create_video_project,
    is_video_request, propose_video_adaptation,
)


class VideoEvolutionTests(unittest.TestCase):
    def test_video_requests_are_detected(self):
        self.assertTrue(is_video_request("Create a 30 second commercial for my product"))
        self.assertTrue(is_video_request("Make a short film about space exploration"))
        self.assertFalse(is_video_request("Help me find a friend"))

    def test_commercial_plan_is_bounded_and_versioned(self):
        plan = create_video_project(
            "Create a commercial for a new reusable water bottle",
            {"duration_seconds": 30, "aspect_ratio": "9:16", "resolution": "1080p"},
        )
        self.assertEqual(plan["version"], "greenco.video-project.v1")
        self.assertEqual(plan["project"]["format"], "commercial")
        self.assertEqual(plan["project"]["duration_seconds"], 30)
        self.assertEqual(plan["project"]["aspect_ratio"], "9:16")
        self.assertFalse(plan["production"]["rendering_enabled"])
        self.assertFalse(plan["production"]["external_provider_called"])
        self.assertTrue(plan["rights_and_safety"]["require_human_review_before_publication"])

    def test_untrusted_preferences_fall_back_to_safe_defaults(self):
        plan = create_video_project("Make a movie", {
            "duration_seconds": 999999, "aspect_ratio": "odd", "resolution": "8k",
        })
        self.assertEqual(plan["project"]["duration_seconds"], 7200)
        self.assertEqual(plan["project"]["aspect_ratio"], "16:9")
        self.assertEqual(plan["project"]["resolution"], "1080p")

    def test_feedback_requires_explicit_opt_in_to_adapt(self):
        feedback = build_video_feedback(
            dimension="pacing", rating=2, explicit_opt_in=False
        )
        self.assertEqual(feedback["version"], FEEDBACK_VERSION)
        proposal = propose_video_adaptation(feedback)
        self.assertFalse(proposal["eligible"])
        self.assertEqual(proposal["reason"], "project_adaptation_consent_required")

    def test_low_rating_creates_project_local_revision_proposal_only(self):
        feedback = build_video_feedback(
            dimension="continuity", rating=1, explicit_opt_in=True,
            project_revision=2, note="Character continuity drifted",
        )
        proposal = propose_video_adaptation(feedback)
        self.assertTrue(proposal["eligible"])
        self.assertEqual(proposal["action"], "revise_dimension_in_next_project_iteration")
        self.assertFalse(proposal["project_mutated"])
        self.assertFalse(proposal["shared_training_written"])
        self.assertFalse(proposal["model_or_code_changed"])

    def test_high_rating_preserves_successful_characteristics(self):
        feedback = build_video_feedback(
            dimension="visual_style", rating=5, explicit_opt_in=True
        )
        self.assertEqual(
            propose_video_adaptation(feedback)["action"],
            "preserve_successful_characteristics",
        )

    def test_empty_brief_is_rejected(self):
        with self.assertRaises(ValueError):
            create_video_project("  ")


if __name__ == "__main__":
    unittest.main()
