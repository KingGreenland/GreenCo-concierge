import unittest
from datetime import datetime, timedelta, timezone

from custom_voice_consent import (
    CustomVoiceConsent, VoiceConsentError, may_synthesize, revoke_voice,
    synthesis_disclosure, validate_recording_manifest,
)


class CustomVoiceConsentTests(unittest.TestCase):
    def payload(self, now):
        return {
            "voice_id": "voice-123",
            "owner_member_id": "member-owner",
            "speaker_member_id": "member-speaker",
            "voice_type": "consenting_person",
            "speaker_name": "Taylor",
            "consent_record_id": "consent-456",
            "consented_at": now,
            "expires_at": now + timedelta(days=90),
            "purpose": "Private Concierge comfort conversations",
            "provider_voice_ref": "provider-managed-ref",
            "consent_verified": True,
            "recording_owner_present": True,
        }

    def test_explicit_present_speaker_consent_enables_voice(self):
        now = datetime.now(timezone.utc)
        consent = CustomVoiceConsent.build(self.payload(now), now=now)
        self.assertTrue(may_synthesize(consent, now=now))

    def test_rejects_absent_speaker_or_unverified_consent(self):
        now = datetime.now(timezone.utc)
        data = self.payload(now)
        data["recording_owner_present"] = False
        with self.assertRaises(VoiceConsentError):
            CustomVoiceConsent.build(data, now=now)
        data = self.payload(now)
        data["consent_verified"] = False
        with self.assertRaises(VoiceConsentError):
            CustomVoiceConsent.build(data, now=now)

    def test_self_recorded_voice_must_be_the_members_own_voice(self):
        now = datetime.now(timezone.utc)
        data = self.payload(now)
        data.update(voice_type="self_recorded", speaker_member_id="someone-else")
        with self.assertRaises(VoiceConsentError):
            CustomVoiceConsent.build(data, now=now)

    def test_consent_expiry_blocks_synthesis(self):
        now = datetime.now(timezone.utc)
        data = self.payload(now)
        data["expires_at"] = now - timedelta(seconds=1)
        with self.assertRaises(VoiceConsentError):
            CustomVoiceConsent.build(data, now=now)

    def test_recording_manifest_requires_encrypted_private_storage_and_no_logs(self):
        manifest = {
            "sample_count": 5, "total_duration_seconds": 90,
            "encrypted_at_rest": True, "raw_audio_in_application_logs": False,
            "publicly_accessible": False,
        }
        self.assertEqual(validate_recording_manifest(manifest)["sample_count"], 5)
        manifest["encrypted_at_rest"] = False
        with self.assertRaises(VoiceConsentError):
            validate_recording_manifest(manifest)

    def test_only_owner_or_speaker_can_revoke_and_revocation_deletes_assets(self):
        now = datetime.now(timezone.utc)
        consent = CustomVoiceConsent.build(self.payload(now), now=now)
        with self.assertRaises(VoiceConsentError):
            revoke_voice(consent, "unrelated-member")
        result = revoke_voice(consent, "member-speaker")
        self.assertTrue(result["disable_provider_voice"])
        self.assertTrue(result["delete_recordings_and_template"])

    def test_synthetic_voice_is_disclosed_not_misrepresented_as_live(self):
        disclosure = synthesis_disclosure("Taylor's voice")
        self.assertFalse(disclosure["is_live_person"])
        self.assertFalse(disclosure["is_actual_message_from_speaker"])
        self.assertIn("AI-generated", disclosure["notice"])


if __name__ == "__main__":
    unittest.main()
