import os
import unittest
from unittest.mock import patch

import member_identity


class MemberIdentityValidationTests(unittest.TestCase):
    def test_member_uuid_is_canonicalized(self):
        value = "A0B1C2D3-E4F5-4678-9ABC-0123456789AB"
        self.assertEqual(member_identity._member_uuid(value), value.lower())

    def test_member_uuid_rejects_untrusted_or_invalid_values(self):
        for value in ("", None, "not-a-uuid"):
            with self.subTest(value=value):
                with self.assertRaises(member_identity.IdentityError):
                    member_identity._member_uuid(value)

    def test_credential_base64url_round_trip(self):
        raw = b"credential-id-example"
        encoded = member_identity._b64e(raw)
        self.assertEqual(member_identity._b64d(encoded), raw)

    def test_credential_decoder_rejects_invalid_characters_and_empty_values(self):
        for value in ("", "abc$", "not valid"):
            with self.subTest(value=value):
                with self.assertRaises(member_identity.IdentityError):
                    member_identity._b64d(value)

    def test_passkey_fingerprint_format_is_strict(self):
        self.assertTrue(member_identity.re_full_hash("a" * 64))
        self.assertFalse(member_identity.re_full_hash("g" * 64))
        self.assertFalse(member_identity.re_full_hash("a" * 63))

    def test_webauthn_requires_https_origin_and_matching_rp_id(self):
        with patch.dict(os.environ, {"WEBAUTHN_ORIGIN": "https://members.example.com", "WEBAUTHN_RP_ID": "example.com"}):
            self.assertEqual(member_identity._webauthn_config(), ("https://members.example.com", "example.com"))
        with patch.dict(os.environ, {"WEBAUTHN_ORIGIN": "http://members.example.com", "WEBAUTHN_RP_ID": "example.com"}):
            with self.assertRaises(RuntimeError):
                member_identity._webauthn_config()
        with patch.dict(os.environ, {"WEBAUTHN_ORIGIN": "https://evil-example.net", "WEBAUTHN_RP_ID": "example.com"}):
            with self.assertRaises(RuntimeError):
                member_identity._webauthn_config()

    def test_identity_summary_reads_existing_record_without_provisioning(self):
        import member_identity
        from unittest.mock import MagicMock
        conn = MagicMock()
        conn.execute.side_effect = [
            MagicMock(fetchone=MagicMock(return_value={
                "user_id": "a0b1c2d3-e4f5-4678-9abc-0123456789ab",
                "concierge_id": "b0b1c2d3-e4f5-4678-9abc-0123456789ab",
                "identity_version": 1, "created_at": None,
            })),
            MagicMock(fetchone=MagicMock(return_value={"count": 0})),
        ]
        manager = MagicMock()
        manager.__enter__.return_value = conn
        with patch("member_identity.database.application_read_only_connection", return_value=manager), \
             patch.object(member_identity, "ensure_identity", side_effect=AssertionError("GET provisioned identity")):
            result = member_identity.identity_summary("a0b1c2d3-e4f5-4678-9abc-0123456789ab")
        self.assertEqual(result["identity_status"], "provisioned")
        self.assertEqual(result["active_passkeys"], 0)
        self.assertEqual(conn.execute.call_count, 2)

    def test_audit_rejects_unknown_event_before_database_access(self):
        with self.assertRaises(member_identity.IdentityError):
            member_identity.record_event("a0b1c2d3-e4f5-4678-9abc-0123456789ab", "arbitrary.event")

    def test_audit_rejects_oversized_metadata_before_database_access(self):
        with self.assertRaises(member_identity.IdentityError):
            member_identity.record_event(
                "a0b1c2d3-e4f5-4678-9abc-0123456789ab",
                "profile.updated",
                details={"note": "x" * 2100},
            )


if __name__ == "__main__":
    unittest.main()
