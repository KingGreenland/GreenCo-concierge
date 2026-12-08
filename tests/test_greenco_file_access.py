"""Tests for creator-owned remote-concierge file authorization."""
import unittest

from greenco_file_access import authorize_file_access


def file_record(**overrides):
    record = {
        "file_id": "file-123",
        "owner_id": "user-owner",
        "creator_id": "user-owner",
        "owner_account_id": "account-1",
        "origin_concierge_id": "concierge-phone",
        "classification": "internal",
        "permissions": {"read": ["user-collaborator"], "write": ["user-collaborator"]},
    }
    record.update(overrides)
    return record


def principal(**overrides):
    value = {
        "authenticated": True,
        "subject_id": "user-owner",
        "account_id": "account-1",
        "concierge_id": "concierge-desktop",
        "identity_provider": "greenco-account",
    }
    value.update(overrides)
    return value


class CreatorOwnedFileAccessTests(unittest.TestCase):
    def test_owner_can_read_from_another_authenticated_concierge(self):
        result = authorize_file_access(file_record(), principal(), "read")
        self.assertTrue(result.allowed)
        self.assertEqual(result.reason, "owner_creator_or_acl_authorized")
        self.assertEqual(result.audit["concierge_id"], "concierge-desktop")

    def test_request_body_identity_without_verified_authentication_is_denied(self):
        result = authorize_file_access(
            file_record(),
            principal(authenticated=False),
            "read",
        )
        self.assertFalse(result.allowed)
        self.assertEqual(result.reason, "verified_identity_required")

    def test_creator_can_read_but_cannot_delete_without_owner_approval(self):
        record = file_record(owner_id="user-owner", creator_id="user-creator")
        creator = principal(subject_id="user-creator")
        self.assertTrue(authorize_file_access(record, creator, "read").allowed)
        denied = authorize_file_access(record, creator, "delete")
        self.assertFalse(denied.allowed)
        self.assertTrue(denied.requires_owner_approval)

    def test_explicit_acl_grant_allows_read_from_remote_concierge(self):
        record = file_record(owner_id="user-owner", creator_id="user-other")
        collaborator = principal(subject_id="user-collaborator")
        result = authorize_file_access(record, collaborator, "read")
        self.assertTrue(result.allowed)

    def test_unlisted_remote_subject_is_denied(self):
        record = file_record(owner_id="user-owner", creator_id="user-other")
        stranger = principal(subject_id="user-stranger")
        result = authorize_file_access(record, stranger, "read")
        self.assertFalse(result.allowed)
        self.assertEqual(result.reason, "no_owner_or_creator_grant")

    def test_cross_account_access_is_denied_even_with_matching_subject_id(self):
        result = authorize_file_access(
            file_record(),
            principal(account_id="different-account"),
            "read",
        )
        self.assertFalse(result.allowed)
        self.assertEqual(result.reason, "account_boundary_mismatch")

    def test_confidential_file_requires_recent_step_up_verification(self):
        record = file_record(classification="confidential")
        result = authorize_file_access(record, principal(), "read")
        self.assertFalse(result.allowed)
        self.assertTrue(result.requires_step_up)
        self.assertEqual(result.reason, "step_up_verification_required")

    def test_step_up_verification_must_match_authenticated_subject_and_account(self):
        record = file_record(classification="restricted")
        proof = {
            "step_up_verified": True,
            "subject_id": "someone-else",
            "account_id": "account-1",
            "identity_provider": "greenco-account",
            "recent": True,
        }
        result = authorize_file_access(record, principal(), "read", proof)
        self.assertFalse(result.allowed)
        self.assertTrue(result.requires_step_up)

    def test_non_owner_sensitive_write_requires_step_up_and_owner_approval(self):
        record = file_record(
            owner_id="user-owner",
            creator_id="user-collaborator",
            classification="secret",
        )
        collaborator = principal(subject_id="user-collaborator")
        step_up = {
            "step_up_verified": True,
            "subject_id": "user-collaborator",
            "account_id": "account-1",
            "identity_provider": "greenco-account",
            "recent": True,
        }
        held = authorize_file_access(record, collaborator, "write", step_up)
        self.assertFalse(held.allowed)
        self.assertTrue(held.requires_owner_approval)
        approval = dict(step_up, owner_approval=True, owner_id="user-owner",
                        file_id="file-123", action="write")
        granted = authorize_file_access(record, collaborator, "write", approval)
        self.assertTrue(granted.allowed)

    def test_unknown_classification_and_unsupported_action_fail_closed(self):
        unknown = authorize_file_access(
            file_record(classification="mystery"), principal(), "read"
        )
        unsupported = authorize_file_access(file_record(), principal(), "admin")
        self.assertFalse(unknown.allowed)
        self.assertFalse(unsupported.allowed)

    def test_incomplete_file_provenance_fails_closed(self):
        record = file_record()
        del record["origin_concierge_id"]
        result = authorize_file_access(record, principal(), "read")
        self.assertFalse(result.allowed)
        self.assertEqual(result.reason, "file_ownership_metadata_incomplete")


if __name__ == "__main__":
    unittest.main()
