import unittest

from video_evolution import (
    FEEDBACK_VERSION, build_cast_member, build_casting_manifest,
    build_video_feedback, create_video_project, is_video_request,
    propose_video_adaptation,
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
        self.assertTrue(plan["production"]["rendering_engine"]["code_present"])
        self.assertFalse(plan["production"]["rendering_engine"]["connected_to_concierge"])
        self.assertFalse(plan["production"]["rendering_engine"]["export_enabled"])
        self.assertFalse(plan["production"]["external_provider_called"])
        self.assertTrue(plan["rights_and_safety"]["require_human_review_before_publication"])

    def test_untrusted_preferences_fall_back_to_safe_defaults(self):
        plan = create_video_project("Make a movie", {
            "duration_seconds": 999999, "aspect_ratio": "odd", "resolution": "8k",
        })
        self.assertEqual(plan["project"]["duration_seconds"], 7200)
        self.assertEqual(plan["project"]["aspect_ratio"], "16:9")
        self.assertEqual(plan["project"]["resolution"], "1080p")


    def test_movie_cast_supports_personal_stock_downloaded_and_generated_images(self):
        cast = [
            {"display_name": "Me", "role": "Lead", "image_source": "personal_upload", "is_real_person": True, "image_rights_confirmed": True, "likeness_consent": True, "use_voice": True, "voice_consent": True, "asset_id": "private-asset-1"},
            {"display_name": "Friend", "role": "Pilot", "image_source": "downloaded_import", "is_real_person": True, "image_rights_confirmed": True, "likeness_consent": True},
            {"display_name": "Stock Actor", "role": "Doctor", "image_source": "stock_library", "image_rights_confirmed": True},
            {"display_name": "Robot", "role": "Engineer", "image_source": "generated_character", "image_rights_confirmed": True},
        ]
        manifest = build_casting_manifest(cast)
        self.assertEqual(manifest["cast_count"], 4)
        self.assertFalse(manifest["likeness_generation_enabled"])
        self.assertFalse(manifest["voice_cloning_enabled"])
        self.assertEqual(manifest["cast"][0]["asset_id"], "private-asset-1")

    def test_character_design_fields_are_preserved_and_bounded(self):
        member = build_cast_member({
            "display_name": "Blonde Lead", "role": "Lead protagonist",
            "image_source": "generated_character", "image_rights_confirmed": True,
            "character_design": {
                "presentation": "Feminine", "body_build": "Petite",
                "hair": "Long flowing hair", "hair_color": "Blonde",
                "wardrobe": "Customizable glamorous wardrobe",
                "visual_style": "Photorealistic fictional character",
            },
        })
        self.assertEqual(member["character_design"]["body_build"], "Petite")
        self.assertEqual(member["character_design"]["hair_color"], "Blonde")
        self.assertFalse(member["is_real_person"])

    def test_full_character_dynamics_are_preserved(self):
        member = build_cast_member({
            "display_name": "Original Hero", "role": "Lead",
            "image_source": "generated_character", "image_rights_confirmed": True,
            "character_design": {
                "age_range": "Adult, 31–45", "stature": "Tall",
                "complexion": "Warm medium", "eye_color": "Hazel",
                "facial_details": "Neatly groomed beard",
                "personality": "Patient and brave",
                "movement_style": "Measured athletic movement",
                "voice_style": "Warm low register",
                "accessories": "Utility belt",
            },
        })
        design = member["character_design"]
        self.assertEqual(design["age_range"], "Adult, 31–45")
        self.assertEqual(design["eye_color"], "Hazel")
        self.assertEqual(design["personality"], "Patient and brave")
        self.assertEqual(design["movement_style"], "Measured athletic movement")
        self.assertEqual(design["voice_style"], "Warm low register")
        self.assertEqual(design["accessories"], "Utility belt")

    def test_character_design_rejects_non_text_values(self):
        with self.assertRaisesRegex(ValueError, "must be text"):
            build_cast_member({
                "display_name": "Lead", "role": "Lead",
                "image_source": "generated_character", "image_rights_confirmed": True,
                "character_design": {"body_build": ["Muscular"]},
            })

    def test_real_person_requires_explicit_likeness_consent(self):
        with self.assertRaisesRegex(ValueError, "likeness"):
            build_cast_member({"display_name": "Friend", "role": "Lead", "image_source": "personal_upload", "is_real_person": True, "image_rights_confirmed": True})

    def test_real_person_voice_requires_separate_consent(self):
        with self.assertRaisesRegex(ValueError, "voice"):
            build_cast_member({"display_name": "Friend", "role": "Lead", "image_source": "downloaded_import", "is_real_person": True, "image_rights_confirmed": True, "likeness_consent": True, "use_voice": True})

    def test_every_cast_image_requires_usage_rights(self):
        with self.assertRaisesRegex(ValueError, "permission"):
            build_cast_member({"display_name": "Actor", "role": "Lead", "image_source": "stock_library"})

    def test_cast_ids_must_be_unique_and_cast_is_bounded(self):
        item = {"cast_id": "same", "display_name": "Actor", "role": "Lead", "image_source": "generated_character", "image_rights_confirmed": True}
        with self.assertRaisesRegex(ValueError, "unique"):
            build_casting_manifest([item, item])
        with self.assertRaisesRegex(ValueError, "no more than"):
            build_casting_manifest([item] * 41)

    def test_video_project_includes_cast_and_casting_stage(self):
        plan = create_video_project("Make a movie", {"cast": [{"display_name": "Me", "role": "Lead", "image_source": "personal_upload", "is_real_person": True, "image_rights_confirmed": True, "likeness_consent": True}]})
        self.assertEqual(plan["production"]["casting"]["cast_count"], 1)
        self.assertIn("casting_and_likeness_review", plan["production"]["stages"])
        self.assertTrue(plan["rights_and_safety"]["require_per_person_likeness_consent"])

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
