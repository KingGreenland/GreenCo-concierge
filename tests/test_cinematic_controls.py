import unittest

from cinematic_controls import (
    CinematicProfileError, cinematic_shot_report, lighting_quality_checks,
    motion_quality_checks, validate_scene_style,
)


class CinematicControlsTests(unittest.TestCase):
    def test_sunlight_preserves_highlights_and_exposure(self):
        result = lighting_quality_checks({
            "mean_luma": 145, "clipped_highlight_fraction": 0.005,
            "clipped_shadow_fraction": 0.02,
        }, "sunlight")
        self.assertTrue(result["passed"])

    def test_night_scene_is_not_forced_to_daylight_brightness(self):
        result = lighting_quality_checks({
            "mean_luma": 28, "clipped_highlight_fraction": 0.005,
            "clipped_shadow_fraction": 0.08,
        }, "night")
        self.assertTrue(result["passed"])

    def test_dusk_uses_its_own_exposure_range(self):
        result = lighting_quality_checks({
            "mean_luma": 85, "clipped_highlight_fraction": 0.005,
            "clipped_shadow_fraction": 0.08,
        }, "dusk_orange")
        self.assertTrue(result["passed"])

    def test_water_profile_requires_matching_environment(self):
        with self.assertRaisesRegex(CinematicProfileError, "require"):
            validate_scene_style({"environment": "desert", "water_motion": "breaking_wave"})

    def test_ocean_breach_flags_required_human_motion_review(self):
        style = {
            "lighting": "sunlight", "environment": "ocean",
            "action_pace": "fast", "camera_move": "tracking",
            "water_motion": "breaching_surf",
        }
        report = cinematic_shot_report({
            "mean_luma": 130, "clipped_highlight_fraction": 0.01,
            "clipped_shadow_fraction": 0.05, "duplicate_frame_ratio": 0.0,
            "cadence_irregularity": 0.02,
        }, style)
        self.assertFalse(report["motion_report"]["passed"])
        self.assertIn("water_motion_review_required", report["motion_report"]["checks"])

    def test_fast_action_rejects_high_duplicate_frame_ratio(self):
        report = motion_quality_checks({
            "duplicate_frame_ratio": 0.12, "cadence_irregularity": 0.02,
        }, "fast", "tracking")
        self.assertFalse(report["passed"])

    def test_invalid_camera_motion_is_rejected(self):
        with self.assertRaises(CinematicProfileError):
            validate_scene_style({"camera_move": "teleport"})

    def test_defaults_preserve_natural_color_and_detail(self):
        style = validate_scene_style({})
        self.assertTrue(style["preserve_natural_color"])
        self.assertTrue(style["preserve_shadow_detail"])
        self.assertTrue(style["preserve_highlight_detail"])


if __name__ == "__main__":
    unittest.main()
