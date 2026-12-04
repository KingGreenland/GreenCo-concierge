import unittest

from voice_identity import (
    Decision, OwnerVoiceProfile, VoiceObservation, approve_guest_access,
    evaluate_speaker, guest_action_allowed,
)


class VoiceIdentityPolicyTests(unittest.TestCase):
    def setUp(self):
        self.profile = OwnerVoiceProfile(
            member_id="owner-123",
            encrypted_template_ref="vault://voice-template/abc",
            trusted_device_ids=frozenset({"owner-phone"}),
            enrolled_at="2026-12-04T00:00:00Z",
        )

    def test_live_owner_can_issue_routine_command_without_repeated_questions(self):
        obs = VoiceObservation(0.97, True)
        self.assertEqual(evaluate_speaker(self.profile, obs, "read"), Decision.OWNER_ROUTINE)

    def test_sensitive_action_requires_trusted_device_and_fresh_challenge(self):
        obs = VoiceObservation(0.98, True, "owner-phone", False)
        self.assertEqual(evaluate_speaker(self.profile, obs, "payment"), Decision.OWNER_STEP_UP)

    def test_sensitive_action_passes_after_step_up(self):
        obs = VoiceObservation(0.98, True, "owner-phone", True)
        self.assertEqual(evaluate_speaker(self.profile, obs, "payment"), Decision.OWNER_ROUTINE)

    def test_unknown_or_replayed_speaker_is_not_owner(self):
        obs = VoiceObservation(0.99, False, "unknown-device", False)
        self.assertEqual(evaluate_speaker(self.profile, obs, "read"), Decision.ASK_OWNER)

    def test_low_similarity_prompts_owner(self):
        obs = VoiceObservation(0.60, True)
        self.assertEqual(evaluate_speaker(self.profile, obs, "read"), Decision.ASK_OWNER)

    def test_guest_consent_requires_verbal_challenge_and_trusted_device(self):
        obs = VoiceObservation(0.98, True, "owner-phone", True)
        denied = approve_guest_access(
            profile=self.profile, observation=obs, guest_session_id="guest-1",
            purpose="ask for weather", allowed_actions=frozenset({"read"}),
            now_epoch=100, expires_at_epoch=200, owner_spoke_challenge=True,
            trusted_device_confirmed=False,
        )
        self.assertIsNone(denied)

    def test_guest_consent_is_limited_to_session_action_and_expiry(self):
        obs = VoiceObservation(0.98, True, "owner-phone", True)
        consent = approve_guest_access(
            profile=self.profile, observation=obs, guest_session_id="guest-1",
            purpose="ask for weather", allowed_actions=frozenset({"read"}),
            now_epoch=100, expires_at_epoch=200, owner_spoke_challenge=True,
            trusted_device_confirmed=True,
        )
        self.assertIsNotNone(consent)
        self.assertTrue(guest_action_allowed(
            consent, owner_member_id="owner-123", guest_session_id="guest-1",
            action="read", now_epoch=150,
        ))
        self.assertFalse(guest_action_allowed(
            consent, owner_member_id="owner-123", guest_session_id="guest-2",
            action="read", now_epoch=150,
        ))
        self.assertFalse(guest_action_allowed(
            consent, owner_member_id="owner-123", guest_session_id="guest-1",
            action="delete", now_epoch=150,
        ))
        self.assertFalse(guest_action_allowed(
            consent, owner_member_id="owner-123", guest_session_id="guest-1",
            action="read", now_epoch=200,
        ))

    def test_guest_consent_maximum_duration_is_15_minutes(self):
        obs = VoiceObservation(0.98, True, "owner-phone", True)
        consent = approve_guest_access(
            profile=self.profile, observation=obs, guest_session_id="guest-1",
            purpose="temporary use", allowed_actions=frozenset({"read"}),
            now_epoch=100, expires_at_epoch=100 + 16 * 60,
            owner_spoke_challenge=True, trusted_device_confirmed=True,
        )
        self.assertIsNone(consent)


if __name__ == "__main__":
    unittest.main()
